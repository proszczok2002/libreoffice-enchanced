# libreoffice enchanced

[English](README.md) · [Polski](README.pl.md) · [Deutsch](README.de.md) · [Hrvatski](README.hr.md) · [Français](README.fr.md) · [Русский](README.ru.md) · [Español](README.es.md)

[Descargar la última versión](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest) · [Historial de versiones](CHANGELOG.md)

Este complemento de NVDA permite leer y editar documentos de LibreOffice en Windows. En Writer añade un modo exploración similar al de las páginas web, un modo foco para editar, anuncios de formato y lectura continua desde el cursor de edición. También es compatible con Calc, Impress, Draw, Base y Math.

## Instalación

La versión 1.1.15 se puede instalar con NVDA 2023.3 o posterior. Las pruebas interactivas se realizaron con NVDA 2026.3.1 y LibreOffice 26.8.3.1. El complemento admite las instalaciones MSI de LibreOffice y las distribuciones PortableApps que tengan un entorno UNO integrado operativo.

Si ya tiene instalado el complemento, abra **Herramientas → libreoffice enchanced → Actualizaciones → Buscar ahora…** en el menú de NVDA. Confirme la descarga y reinicie NVDA cuando se le indique.

1. Descargue el paquete `.nvda-addon` desde [la página de versiones de GitHub](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest).
2. En NVDA, abra **Herramientas → Tienda de complementos → Instalar desde una fuente externa** y seleccione el paquete. También puede abrir el archivo descargado directamente en Windows.
3. Reinicie NVDA cuando se le indique. Si hay una versión anterior instalada, el paquete la actualizará.

El complemento utiliza el idioma de visualización de Windows para sus mensajes y cuadros de diálogo. Admite inglés, polaco, alemán, croata, francés, ruso y español. Si Windows usa otro idioma, el complemento utiliza el inglés. Los anuncios propios de NVDA y los botones del sistema siguen los idiomas configurados en NVDA y Windows, respectivamente.

### Visual C++ para LibreOffice

En el menú Herramientas de NVDA, abra **libreoffice enchanced → Visual C++ para LibreOffice**. Compruebe la instalación registrada o seleccione `LibreOfficePortable.exe` o `soffice.exe`. Después del inicio, el complemento comprueba la instalación registrada en segundo plano. Si faltan bibliotecas necesarias, indica sus nombres y la arquitectura del programa. Confirme para descargar y abrir el instalador oficial firmado por Microsoft. [Redistribuible de Microsoft Visual C++](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist)

## Writer

| Orden | Acción |
| --- | --- |
| `NVDA+Espacio` | Alterna entre el modo foco y el modo exploración. Al volver al modo foco, el cursor de edición se sitúa en la posición de lectura. |
| `H` y `1` a `6` | En modo exploración, salta al siguiente encabezado o al siguiente del nivel indicado. Añada `Mayús` para retroceder. |
| `K` o `Tab`, luego `Intro` | Localiza y activa un enlace, incluidos los enlaces al índice y los que llevan del índice a las secciones. |
| `T`, luego `Ctrl+Alt+flechas` | Localiza una tabla y recorre sus celdas, incluidas las combinadas. NVDA anuncia el texto, la posición y los encabezados disponibles. |
| `NVDA+F7` | Abre la lista de enlaces, encabezados, tablas y comentarios. |
| `NVDA+F5` | Vuelve a leer el documento para actualizar su contenido en modo exploración. |
| `NVDA+flecha abajo` en la distribución de teclado de escritorio, `NVDA+A` en la de portátil | Lee desde la posición actual hasta el final. En modo foco, el cursor de edición sigue la lectura. |
| `NVDA+F` | Anuncia el formato en la posición del cursor de revisión. |

Cuando un documento guardado en una unidad local recibe el foco por primera vez, el complemento prepara su contenido en segundo plano. Lo reutiliza mientras no se modifique el documento. Tras una edición, vuelva al modo exploración o active «Leer todo» para leer el contenido actualizado.

Si la preparación tarda, NVDA anuncia «Preparando el documento de Writer». Espere a oír el cambio de modo, la confirmación de que se ha actualizado el contenido o el inicio de la lectura. Si interrumpe la preparación, repita la orden al volver al documento.

Use el modificador configurado como tecla NVDA, por ejemplo `Insert` del teclado principal o `Insert` del teclado numérico con el bloqueo numérico desactivado. En modo foco, las flechas leen el texto y el nivel de los encabezados. Las opciones de formato de documentos de NVDA determinan los atributos que se anuncian. Si está activado el anuncio de páginas, NVDA indica el número de página cuando cambia.

Writer conserva sus atajos de edición habituales. El complemento anuncia el resultado de `Ctrl+E`, `Ctrl+L`, `Ctrl+R` y `Ctrl+J` para la alineación, de `Ctrl+B`, `Ctrl+I`, `Ctrl+U` y `Ctrl+D` para el formato de carácter, de `Ctrl+Mayús+P` y `Ctrl+Mayús+B` para el superíndice y el subíndice, y de `Ctrl+0` a `Ctrl+5` para los estilos de párrafo. También anuncia el nuevo tamaño de letra al usar un atajo de tamaño compatible. Si se pulsa otra tecla antes de que se oiga el anuncio, se descarta el anuncio que ya no corresponde.

## Otras aplicaciones

| Aplicación | Funciones |
| --- | --- |
| Calc | `NVDA+Espacio` activa o desactiva la revisión de celdas. Use las flechas o `Ctrl+Alt+flechas` para desplazarse. `NVDA+F7` muestra las hojas, los gráficos, las fórmulas, las notas y los campos de formulario. `NVDA+Alt+C` lee la nota de la celda. Pulse dos veces para abrir su texto. `NVDA+Mayús+C` define los encabezados de columna y `NVDA+Mayús+R` los de fila durante la sesión actual. Pulse dos veces para borrar la definición correspondiente. |
| Impress y Draw | `NVDA+Espacio` abre el contenido de la diapositiva o la página para su lectura. `Escape` vuelve al documento. `NVDA+F7` abre la lista de diapositivas, páginas u objetos, según la aplicación. Durante una presentación con diapositivas de Impress, las flechas cambian de diapositiva y `Ctrl+Mayús+S` alterna entre el contenido y las notas del orador. |
| Base | En la vista de datos de una tabla, `NVDA+Espacio` activa o desactiva la revisión de la cuadrícula, `Ctrl+Alt+flechas` recorre las celdas y `NVDA+F7` abre la fila actual para su lectura. |
| Math | `NVDA+Espacio` o `NVDA+F7` abre el código fuente de la fórmula actual como texto. |

En los editores de texto de las seis aplicaciones, `Ctrl+A` anuncia el número de caracteres seleccionados. En Writer funciona en modo foco y en modo exploración. Use `Ctrl+C` para copiar la selección. En la cuadrícula de Calc, `Ctrl+A` selecciona las celdas según las reglas habituales de la hoja de cálculo.

## Centro de accesibilidad

En el menú de NVDA, abra **Herramientas → libreoffice enchanced → Opciones de accesibilidad…**. En la pestaña General puede activar o desactivar todas las mejoras y elegir si se muestran automáticamente las notas de la versión. Las pestañas Writer, Calc, Impress, Draw, Base y Math permiten desactivar el módulo de una aplicación o elegir las funciones que utiliza. Pulse Aceptar y reinicie NVDA para aplicar los cambios.

Al reiniciar NVDA tras una actualización, las notas de la versión instalada se abren automáticamente una vez. El foco se sitúa en el campo de texto de solo lectura. Pulse Tab para llegar a los botones Copiar al portapapeles y Cerrar. Para volver a leer las notas, seleccione **Actualizaciones → Mostrar las notas de la versión instalada**.

## Actualizaciones, sitio web y apoyo

Pulse `NVDA+N` y abra **Herramientas → libreoffice enchanced**.

- El submenú **Actualizaciones** ofrece **Buscar ahora…**, **Opciones de actualización…** y **Abrir la última versión en GitHub**. Esta última opción abre la versión en el navegador. De forma predeterminada, se buscan actualizaciones unos 10 segundos después de iniciarse NVDA y luego cada 60 minutos. La búsqueda al inicio se configura por separado. Un intervalo de `0` desactiva las comprobaciones periódicas. Siempre se puede hacer una búsqueda manual. El sonido de advertencia de Windows acompaña las propuestas de actualización y las solicitudes de reinicio. Si una búsqueda manual no encuentra novedades, suena un solo aviso y se anuncia «No hay actualizaciones disponibles. Ya tiene la última versión». El sonido informativo también indica el inicio de una descarga o que ya hay una operación en curso.
- Cuando hay una versión nueva, NVDA anuncia el número y pide confirmación antes de descargarla e instalarla. Tras la confirmación, el complemento descarga el paquete, verifica su tamaño y su suma SHA-256 y lo entrega a NVDA. Cuando la actualización está preparada, NVDA ofrece reiniciarse.
- **Sitio web del complemento** abre este repositorio. La misma dirección figura en los metadatos que utiliza la opción para abrir el sitio web del complemento en la Tienda de complementos de NVDA. **Guía del usuario** abre la ayuda incluida.
- **Apoyo y contacto** da acceso a PayPal, Revolut, el sitio web del autor y el seguimiento de incidencias del repositorio. [PayPal](https://paypal.me/proszczok) · [Revolut](https://revolut.me/r_rosiejka) · [Sitio web de Proszczok](https://proszczok.pl/) · [Informar de un problema](https://github.com/proszczok2002/libreoffice-enchanced/issues)

## Funcionamiento

Las órdenes UNO se procesan en un hilo en segundo plano. Este se ocupa de preparar documentos de Writer, leer las cuadrículas de Calc y Base, el contenido de presentaciones y dibujos, las listas de elementos y el código fuente de las fórmulas. Si LibreOffice incluye Python, el hilo usa una conexión UNO privada con la instancia de LibreOffice que tiene el foco.

- El módulo de aplicación amplía la compatibilidad de NVDA con LibreOffice. Los objetos IAccessible2 nativos y el cursor de edición de Writer se encargan de la edición habitual. El modo exploración construye intervalos de texto a partir del modelo de documento UNO, presenta la estructura del documento a NVDA y sitúa el cursor de edición en la posición correspondiente a la lectura. [Guía de desarrollo de NVDA](https://api.nvaccess.org/releases/2026.2/documentation/developerGuide.html#packaging-code-as-nvda-add-ons) · [Módulo de LibreOffice en NVDA](https://github.com/nvaccess/nvda/blob/master/source/appModules/soffice.py)
- El análisis de documentos de Writer mediante UNO y las operaciones con el cursor UNO se ejecutan en segundo plano. Así, un análisis prolongado deja libre el hilo principal de NVDA. El complemento obtiene las propiedades por grupos cuando UNO lo permite y utiliza un índice de intervalos para localizar el cursor.
- UNO proporciona la estructura del documento, la numeración, los estilos, las tablas, los hiperenlaces y los modelos de las demás aplicaciones de LibreOffice. Si LibreOffice incluye Python, el complemento se conecta mediante una canalización con nombre de Windows local para el usuario actual. Esta conexión también funciona con versiones portátiles y perfiles independientes. Si LibreOffice no incluye Python, una instalación única registrada en Windows puede exponer UNO a través de COM. Esa solicitud también se ejecuta en segundo plano. El proceso al que pertenece la ventana activa determina qué instancia de LibreOffice recibe la solicitud. Establecer la primera conexión con la canalización puede tardar unos segundos. [SDK de LibreOffice](https://api.libreoffice.org/) · [Modelo de documento](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextDocument.html) · [Cursor de vista](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextViewCursor.html) · [Código fuente de la interfaz UNO de LibreOffice](https://github.com/LibreOffice/core/blob/master/offapi/com/sun/star/text/XTextDocument.idl) · [Registro de UNO en COM](https://api.libreoffice.org/docs/idl/ref/servicecom_1_1sun_1_1star_1_1bridge_1_1OleApplicationRegistration.html)
- El actualizador consulta el punto de acceso público `GET /repos/proszczok2002/libreoffice-enchanced/releases/latest`. Utiliza las versiones estables, compara sus números por componentes numéricos y verifica el paquete con la suma SHA-256 que GitHub proporciona en los metadatos del archivo publicado. También comprueba el identificador del complemento y la versión indicada en el manifiesto. El instalador de NVDA comprueba la compatibilidad con su API. [Última versión en GitHub](https://docs.github.com/en/rest/releases/releases#get-the-latest-release) · [Archivos de las versiones](https://docs.github.com/en/rest/releases/assets)
- El contenido de los documentos y el formato se leen localmente. El actualizador hace solicitudes HTTPS para obtener los metadatos de la versión y el paquete. Las opciones de actualización se guardan en el directorio de configuración de NVDA. Los enlaces de apoyo abren la página seleccionada en el navegador predeterminado.

## Compilación y desarrollo

```powershell
python -X utf8 -B tools/build.py
python -X utf8 -B tools/check_localization.py dist/libreoffice-enchanced-1.1.15.nvda-addon
python -X utf8 -B -m unittest discover -s tests
```

La compilación utiliza la biblioteca estándar de Python. Genera el paquete, el archivo con la suma SHA-256 y los catálogos de idiomas a partir de `translations/*.json`. El directorio `addon/appModules/libreofficeEnchanced` contiene la integración de NVDA con LibreOffice. En `addon/globalPlugins/libreofficeEnchanced` están el menú y el actualizador. El script `tools/make_fixtures.py` crea documentos de prueba.

Para publicar la próxima versión estable, incremente el número de versión en `addon/manifest.ini`, compile el paquete y publique la etiqueta `v<version>` con el archivo llamado exactamente `libreoffice-enchanced-<version>.nvda-addon`. Adjunte el archivo con la suma SHA-256 para las descargas manuales. Marque la versión como la más reciente tras comprobar el archivo y su suma SHA-256 en los metadatos de GitHub.

El código fuente y el paquete se distribuyen bajo la licencia GNU GPL versión 2 o posterior (`GPL-2.0-or-later`). [Texto completo de la licencia](LICENSE)
