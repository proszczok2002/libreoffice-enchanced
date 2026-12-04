"""Register the LibreOffice app module on top of NVDA's built-in support."""

import addonHandler
import api
import appModuleHandler
import config
import core
import eventHandler
import globalPluginHandler
import globalVars
import inputCore
import queueHandler
import ui
import wx
from appModules.soffice import SymphonyDocument
from keyboardHandler import KeyboardInputGesture
from logHandler import log

from appModules.libreofficeEnchanced.accessOptions import allowed, initialize_access_options

from .menu import ToolsMenu
from .releaseNotes import ReleaseNotes
from .updater import Updater


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    executables = ("soffice", "soffice.bin")

    def __init__(self):
        super().__init__()
        self._format_request = None
        access_path = initialize_access_options(globalVars.appArgs.configPath)
        self._registered = allowed()
        self._observing_format = allowed("writer", "writerFormatting")
        if self._registered:
            self._register_app_module()
        if self._observing_format:
            inputCore.decide_executeGesture.register(self._observe_formatting)

        self._updater = self._tools_menu = self._news_timer = None
        if not globalVars.appArgs.secure and not getattr(config, "isAppX", False):
            addon = addonHandler.getCodeAddon()
            self._updater = Updater(addon)
            news = ReleaseNotes(addon)
            self._tools_menu = ToolsMenu(addon, self._updater, access_path, news)
            self._updater.start()
            # A modal dialog must open outside NVDA's core event pump.
            self._news_timer = wx.CallLater(1200, news.show_after_update)

    def _register_app_module(self):
        adopted = []
        with appModuleHandler._getAppModuleLock:
            for executable in self.executables:
                appModuleHandler.registerExecutableWithAppModule(executable, "libreofficeEnchanced")
            for module in tuple(appModuleHandler.runningTable.values()):
                if type(module).__module__ == "appModules.soffice":
                    # NVDA may have resolved an open LibreOffice process during startup.
                    # Keep its identity, since accessibility objects hold references to it.
                    from appModules.libreofficeEnchanced import AppModule

                    module.__class__ = AppModule
                    module._initialize_office_access()
                    # Scripts are bound per instance by NVDA's usual constructor.
                    module.bindGestures({
                        gesture: name[len("script_"):]
                        for name, method in vars(AppModule).items()
                        if name.startswith("script_")
                        for gesture in method.gestures
                    })
                    adopted.append(module)
        if adopted:
            core.callLater(0, self._refresh_adopted_focus, adopted)

    def _refresh_adopted_focus(self, adopted):
        focus = api.getFocusObject()
        if not self._registered or focus is None or not any(focus.appModule is module for module in adopted):
            return
        fresh = api.getDesktopObject().objectWithFocus()
        # Existing objects still have the old overlay. Resolve the real focus
        # again without taking focus back from another window.
        if (
            fresh is not None and fresh.appModule is focus.appModule
            and fresh.windowHandle == focus.windowHandle and api.getFocusObject() is focus
        ):
            eventHandler.queueEvent("gainFocus", fresh)

    def _observe_formatting(self, gesture):
        if not isinstance(gesture, KeyboardInputGesture) or gesture.isModifier:
            return True
        # A subsequent key can move the caret before LibreOffice exposes the new state.
        self._format_request = None
        if "control" not in gesture.modifierNames or inputCore.manager.isInputHelpActive:
            return True

        from appModules.libreofficeEnchanced import AppModule
        from appModules.libreofficeEnchanced.writerFormatting import FORMAT_PROPERTIES, writer_format_key

        key = writer_format_key(gesture)
        if key not in FORMAT_PROPERTIES:
            return True
        focus = api.getFocusObject()
        module = focus.appModule
        if not isinstance(module, AppModule) or not module.editing_writer(focus.windowHandle):
            return True
        bound = gesture.script
        native_format = getattr(SymphonyDocument, "script_changeTextFormatting", None)
        if bound is not None and (native_format is None or getattr(bound, "__func__", None) is not native_format):
            return True

        # Observe the shortcut while NVDA and Writer keep their ordinary key handling.
        request = object()
        self._format_request = request
        queueHandler.queueFunction(
            queueHandler.eventQueue, core.callLater, 120,
            self._read_formatting, request, module, focus.windowHandle, key,
        )
        return True

    def _read_formatting(self, request, module, window, key):
        if self._format_request is not request or not module.editing_writer(window):
            return
        from appModules.libreofficeEnchanced.writerFormatting import read_writer_formatting

        def is_current():
            return self._format_request is request

        module.invalidate_writer_preparation()
        module.writer_worker.submit(
            lambda office: read_writer_formatting(office, key, is_current),
            is_current,
            lambda message: self._report_formatting(request, module, window, message),
        )

    def _report_formatting(self, request, module, window, message):
        if self._format_request is request:
            self._format_request = None
            if message and module.editing_writer(window):
                ui.message(message)

    def terminate(self):
        if self._news_timer is not None:
            self._news_timer.Stop()
        if self._updater is not None:
            self._updater.close()
        if self._tools_menu is not None:
            try:
                self._tools_menu.close()
            except RuntimeError:
                log.debugWarning("Could not detach the libreoffice enchanced menu", exc_info=True)
        if self._observing_format:
            inputCore.decide_executeGesture.unregister(self._observe_formatting)
        self._format_request = None
        if self._registered:
            for executable in self.executables:
                appModuleHandler.unregisterExecutable(executable)
        super().terminate()
