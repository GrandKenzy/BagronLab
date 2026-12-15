# Bibliotecas de BagronLab

Todas las bibliotecas distribuidas por BagronLab comparten la versión declarada en `discentra_central/package.toml`. Este documento reúne instalación, contratos y APIs en un solo lugar.

## sync

`sync/main.bg` define la biblioteca `sync` que acompaña al compilador. La
instalación coloca `sync.lib` en `BAGRON_ROOT/libs/` y la actualiza junto a
Bagron. `library sync as Sync` permite operaciones atómicas como
`Sync.load(cell)` y `Sync.fetch_add(cell, 1)`. Una copia con el mismo nombre en
`BAGRON_ROOT/ulibs/` sustituye por completo su API, sin borrar la estándar.
Para una propuesta propia, usa `library atomics` y parámetros prestados
`atomic T`; el core no impone un planificador ni una sintaxis async.

## standard

`standard` es el nombre semántico del grupo de distribución de BagronLab en
Central. No es una librería del lenguaje ni una carpeta de fuentes: cada
componente conserva su directorio, `main.bg`, nombre de importación y archivo
`.lib` independiente:

```text
BagronLab/
├── io/main.bg       └── io/modules/{args,error,input,output}.bg
├── time/main.bg     └── time/modules/{datetime,duration}.bg
├── mmap/main.bg     └── mmap/modules/mmap.bg
├── mem/main.bg      └── mem/modules/{allocators,bytes,mem}.bg
├── os/main.bg       └── os/modules/{file,filesystem,operations,path,process}.bg
└── string/main.bg   (API completa: texto, alfabetos y hexadecimal)
```

Las cláusulas `System` y `Arch` seleccionan el target de cada librería.
Las bibliotecas nativas fijan también `System` en sus módulos para conservar
sus exports al empaquetarlas desde otro sistema.

Los módulos delegan la comunicación nativa en las librerías canónicas del
laboratorio:

- Windows usa `windows.lib`, con declaraciones Microsoft x64 de `kernel32.dll`.
- Linux usa `linuxbl.lib`, con funciones raw de syscalls x86_64.

### Selección de plataforma

La selección de plataforma sigue este patrón cuando una librería necesita una
ABI nativa:

```bg
#if OS, "windows"
library windows as Win
#elif OS, "linux"
library linuxbl as Linux
#endif
```

Los módulos consumen esos namespaces. No deben añadir `extern` por módulo para
repetir declaraciones de `kernel32`, libc o syscalls. Las carpetas de
componentes en la raíz de `BagronLab` son las unidades de fuente; no hay un
agregador `standard/` ni versiones públicas independientes por componente.

### Distribución e instalación

`discentra_central/package.toml` define la identidad Central `standard`, la
versión común y la lista cerrada de componentes. Esa versión se escribe en
cada `.lib` durante la compilación. Central expone una sola entrada `standard`;
el artefacto `standard.bgsuite` es únicamente el transporte que contiene los
`.lib` separados.

```text
python scripts/build_standard.py
bagron build --hostutils --dry-run
bagron package install standard
```

El constructor valida todos los componentes antes de actualizar `build/`.
La suite requiere un compilador con inferencia de generics, `type_is` y
`compile_error`, además de las correcciones de interoperabilidad y paso de
arrays en constructores de Bagron 0.1.1 en desarrollo. El compilador instalado
de desarrollo todavía puede identificarse como 0.1.0; la release 0.1.0 sin
estas capacidades no basta. Construye el grupo por separado
en Windows y Linux: los paquetes condicionales registran el sistema elegido
al empaquetar. El componente Android conserva su target AArch64/API 35;
esto no convierte el resto de componentes en paquetes Android.

`package install standard` instala cada archivo por separado en
`BAGRON_ROOT/libs/`, por ejemplo `string.lib` y `windows.lib`; no los fusiona.
Usa `bagron package update standard` para actualizar el grupo y
`bagron package uninstall standard` para quitarlo completo. Los componentes
gestionados por el grupo se actualizan o desinstalan como grupo.

Para cambiar la versión, edita una sola vez `version` en
`discentra_central/package.toml` y reconstruye todos los componentes. Hostutils
rechaza sincronizar un artefacto cambiado bajo la misma versión. La
sincronización solo genera metadatos locales; no publica ni crea releases.

### Responsabilidades

Las librerías ofrecen interfaces cómodas como `os.File`, `io.print`, funciones
de tiempo y utilidades de memoria. `windows` y `linuxbl` siguen siendo la
fuente de verdad de sus respectivas ABI; el nombre de grupo `standard` no es
una libc ni un reemplazo de las librerías nativas.

En `io`, `print(valor)` y `println(valor)` infieren el tipo del argumento.
Aceptan `chain`, `char[]`, `buffer[]`, `char`, `bool` y los enteros incorporados
de 8 a 64 bits, incluidos `isize`, `usize` y `byte`. `print` no añade un salto
de línea; `println` añade uno, también para texto vacío. Los flotantes y otros
tipos no admitidos producen un error de compilación.

Sustituye `print_int(x, false)` o `print_chars(x, false)` por `print(x)`, y sus
variantes con `true` por `println(x)`. Los nombres públicos `print_bool`,
`print_buffer`, `print_char`, `print_chars`, `print_int`, `print_size` y
`print_uint` se han retirado. La forma explícita `print<int32>(x)` sigue siendo
válida. Usa `flush()` para vaciar la salida pendiente.

`io.write_buffer` escribe exactamente el número de bytes indicado de un
`buffer[]`, incluidos los ceros internos. El buffer se presta durante la
llamada; `count` no puede superar su longitud dinámica. `print(buffer)` y
`print(char_array)` conservan la semántica de texto terminado en NUL y nunca
leen fuera de su capacidad. `print(chain)` escribe su contenido completo salvo
el terminador final. `byte` se imprime como número decimal; `write_byte` escribe
el byte crudo, incluido cero. Las funciones `write_*` conservan su parámetro
obligatorio `nl: bool`.

`io.arg_count()` devuelve el número de argumentos del proceso actual, incluida
la ruta del ejecutable en el índice cero. `io.arg_copy(index, buffer)` copia un
argumento en un array `char[]`, limita la escritura a la capacidad declarada
del array, escribe el NUL final y devuelve los bytes copiados. Los argumentos
de usuario comienzan en el índice uno. En Windows usa la ABI nativa de Bagron;
en Linux usa el puente de arranque de Bagron sobre `linuxbl`, sin depender
de una CRT.

`io/main.bg` selecciona `windows.lib` para Windows, `linuxbl.lib` para Linux
y `androidlib.lib` para Android con `#if OS`/`#elif OS`; la API de `io` no
expone diferencias entre esos targets.

#### Archivos y rutas

`os/modules/path.bg` analiza y normaliza rutas sin abrir descriptores. Las
operaciones que modifican el sistema de archivos viven en
`os/modules/file.bg`: la clase `File` abre, lee, escribe, reposiciona, sincroniza
y cierra recursos nativos; las funciones auxiliares crean, renombran y eliminan
archivos o directorios.

Los paquetes `windows.lib`, `linuxbl.lib` y `androidlib.lib` son componentes
individuales del grupo y se regeneran desde sus directorios de fuentes.

### Targets portables de `io` y `string`

El codigo fuente de ambas bibliotecas selecciona `windows`, `linuxbl` o `androidlib`
en tiempo de compilacion mediante `#if OS`, pero el paquete `lib1` debe
declarar `System "auto"` **fuera** de esos condicionales. De lo contrario,
el generador conserva el target del sistema donde se empaqueto la biblioteca
(por ejemplo, `windows`) y rechaza su importacion desde Linux, aun cuando
el codigo fuente tenga un backend Linux.

`io/main.bg` mantiene `Arch "auto"`, ya que sus backends nativos seleccionan la
ABI del consumidor. Android requiere un triple explícito, como
`aarch64-linux-android35`, al publicar o compilar el backend nativo.

El constructor grupal respeta el orden de dependencias, valida todos los
componentes y les asigna la misma versión. No empaquetes `io` y `string` con
versiones distintas:

```sh
python scripts/build_standard.py
bagron verify build/string.lib
bagron verify build/io.lib
```

Los manifiestos de ambos componentes deben declarar `targets.System = "auto"`.
La instalación de la suite actualiza los `.lib` independientes desde el mismo
artefacto validado.

## androidlib

Native Android target support for Bagron.

This directory contains the Android ABI layer. Bagron accepts these explicit
Android triples:

- `aarch64-linux-android<api>`
- `x86_64-linux-android<api>`

The current modules expose byte input/output, process termination and
anonymous virtual-memory mapping. Keep the implementation target-native;
do not make `linuxbl`'s x86_64 Linux syscall numbers the Android default.

The current bootstrap also exposes anonymous read/write mapping and unmapping
through Bionic. The ARM64/API 35 source is the first validated baseline; the
x86-64 triple must be compiled and checked before publishing a second package.

The process module exports `Exit(status)` and `trap()`: the former uses the
caller-provided status, while the latter terminates with status `134` for an
unrecoverable contract violation.

Android libraries currently require an explicit full LLVM triple, including
the API level. Do not add a portable `Arch "auto"` declaration here until the
compiler has a package-level policy for selecting an Android ABI and API.

### Current Bagron declarations

The native boundary uses `extern "C" "c":` for Android Bionic. Bionic is
retained as the NDK-supported platform ABI, with its existing `-1` error
convention; these functions do not use desktop glibc. A raw syscall layer would
require separate architecture-specific implementations and error translation.
The package remains AArch64/API 35; it does not advertise a validated x86_64
variant.

## linuxbl

`linuxbl` es la capa de compatibilidad Linux raw de Bagron para x86_64.
Expone syscalls directas mediante funciones `@assembler`; no intenta sustituir
las funciones propias de Bagron ni construir una libc C.

### Constantes compartidas

Las constantes Linux se definen exclusivamente en
`linuxbl/modules/linuxc.bg`. Los consumidores deben importar el módulo y
usar sus nombres mediante el namespace `linuxc`, por ejemplo:

```bg
import linuxc
import files

func open_log(path *: byte) int64:
    return files.openat(linuxc.AT_FDCWD, path, linuxc.O_WRONLY | linuxc.O_CREAT, linuxc.MODE_USER_READ_WRITE)
```

El archivo centraliza descriptores estándar, operaciones relativas a
directorios, flags de apertura, offsets, permisos, memoria mapeada, relojes,
`renameat2` y `getrandom`.

### Contrato raw

Las funciones de `linuxbl` conservan el contrato del kernel:

- los errores se devuelven como valores negativos `-errno`;
- no se escribe `errno` ni se normaliza el resultado como glibc;
- los buffers, punteros y estructuras apuntadas son responsabilidad del
  llamador;
- las funciones no añaden buffering, ownership ni validación de alto nivel.

Los syscalls de sockets también devuelven su resultado raw. Los adaptadores
`Open`, `Accept`, `Connect`, `Bind`, `Listen`, `Send`, `Recv` y `Close`
normalizan los fallos a sus sentinels de compatibilidad. La resolución DNS sí está disponible en `linuxbl` mediante el ABI opcional de libc (`getaddrinfo` y `freeaddrinfo`); no existe un syscall de DNS. El helper público `OpenTcpHost` encapsula esa resolución, la conexión y la configuración del timeout.

`system.exit` termina solo la hebra llamadora; `system.exit_group` termina
el proceso completo. Las nuevas operaciones de archivos `fstat`, `pread64`,
`pwrite64`, `fsync`, `fdatasync` y `ftruncate` conservan los resultados raw
del kernel.
Con `O_APPEND`, Linux puede hacer que `pwrite64` escriba al final del archivo.
`system.trap` eleva `SIGABRT` mediante los syscalls raw de proceso y usa
`exit_group` como respaldo, por lo que no depende de libc.

`process.process_arg_count()` y `process.process_arg_copy()` exponen los
argumentos capturados por el arranque nativo de Bagron. Linux no ofrece un
syscall que recupere `argv` después del arranque, así que esta interfaz usa el
ABI interno de Bagron y no introduce una dependencia de glibc. El índice cero
es la ruta del ejecutable; la copia termina en NUL y devuelve bytes copiados.

La documentación específica de `linuxbl` pertenece a esta carpeta. La
documentación del lenguaje y del compilador debe permanecer en el repositorio
principal de Bagron.

### Integración de Net

`net` usa `linuxbl` para sockets y E/S de archivos, sin redeclarar ABI nativa.
Las entradas añadidas `open_cstr`, `read_chars` y `write_chars` aceptan
punteros de texto de Bagron y mantienen el retorno raw del kernel. Los
wrappers públicos de TCP usan `MSG_NOSIGNAL` al enviar datos para evitar
`SIGPIPE` en conexiones cerradas.

`modules/curl.bg` centraliza los símbolos externos de libcurl y las funciones
C `fopen`/`fclose` usadas por HTTPS. Esta frontera **sí** utiliza libc y
requiere `libcurl.so.4` en Linux. No sustituye a los syscalls raw.
Los descriptores de archivo se cierran con `close`; los sockets usan `Close`.

### Seguridad de rutas en Net

`files.bg` expone `open_read_beneath(root, relative)`, una operación de
solo lectura basada en la syscall Linux x86_64 `openat2` (Linux 5.6+).
Usa `RESOLVE_BENEATH | RESOLVE_NO_SYMLINKS`; rechaza enlaces que salgan de
la raíz, enlaces mágicos y enlaces simbólicos en cualquier componente.
Devuelve un descriptor no negativo o `-errno`, sin abrir fuera del root.
**No** se debe reemplazar por `openat` simple como fallback: en kernels
antiguos el servidor debe fallar de forma segura.

`sockets.bg` ofrece `OpenTcpHost` con iteración por las direcciones que
proporciona `getaddrinfo`, liberación de cada socket fallido y de la lista
DNS, y `ReuseAddress` para listeners que deban reiniciarse rápidamente.
`set_timeout` configura E/S pero **no** garantiza un timeout para un
`connect` bloqueante; queda pendiente implementar nonblocking connect.

### Integración con mmap

`linuxbl/modules/system.bg` incorpora las operaciones nativas
`vm_map_rw`, `vm_unmap` y `vm_protect`. La reserva es un
`mmap` privado/anónimo (`PROT_READ | PROT_WRITE`), la liberación usa
`munmap` y el cambio de protección usa `mprotect`. Los helpers
utilizan `usize` para las direcciones y devuelven 0/false en caso de fallo.
Se usan únicamente en Linux AMD64 y no requieren libc.

La biblioteca `mmap` administra el ownership; **no** llames estos helpers
sobre una región administrada por un objeto `Mapping` sin transferir la
propiedad de forma segura.

### X11: backend gráfico opcional

Los módulos `x11_display.bg`, `x11_events.bg` y `x11_draw.bg`
encapsulan la ABI de `libX11.so.6` para el proyecto `x11gui`.

- `x11_display.bg`: display, ventanas, protocolo de cierre y máscara de eventos.
- `x11_events.bg`: estructura `XEvent` de 192 bytes en AMD64,
  `XPending`, `XNextEvent` y extracción de clic/cierre.
- `x11_draw.bg`: GC, líneas, rectángulos, texto y colores de píxel.

Se mantienen **separados de las syscalls** de Linux: Xlib requiere un
servidor X11 (o XWayland) y es una biblioteca de X.Org, no del kernel.
Los usuarios de funciones raw sin interfaz gráfica no necesitan abrir un
display; `x11gui` exige que `libX11.so.6` esté presente.

Se verificó localmente el layout de `XEvent` contra las cabeceras Xlib de
Linux x86_64. No usar ese layout para otras arquitecturas sin revalidación.
Pruebas de Xvfb y API pública en la sección `x11gui` de este documento.

#### Entrada de teclado X11

`x11_events.bg` incorpora `X11PollInput` (no bloqueante) y
`X11WaitInput` (bloqueante), con `XLookupString` para traducir
`XKeyEvent` al `KeySym` y primer byte Latin-1. Las funciones existentes
`X11PollEvent` y `X11WaitEvent` permanecen disponibles.

El layout `XEvent` de Xlib en Linux AMD64 es de 192 bytes, con
`XKeyEvent.state` en el offset 80 y `keycode` en el offset 84.
Las nuevas salidas de los helpers tienen la forma `mouse: int32[2]`,
`key: usize[3]` (keycode, keysym y estado de modificadores) y
`translated: char[1]`. La capa `x11gui` expone
`last_keycode`, `last_keysym`, `last_modifiers` y
`last_character: uint8`.

No se implementa todavía XIM, texto Unicode/UTF-8, o tratamiento
de composición multicaracter. Todos los accesos Xlib permanecen en
la frontera nativa y no se añaden `extern "C"` a `x11gui`.

### Migración desde gnulibrary

El paquete se llama `linuxbl`: usa `library linuxbl as Linux` y reconstruye
los paquetes dependientes. El nombre anterior no se instala como alias.
Las funciones con arrays consultan `.<len>` y `.<size>` internamente; no
pases longitudes ni tamaños de elemento como parámetros de metadata.
Las fronteras externas usan `extern "C"` y el puente de argumentos usa
`extern "Bagron" "process":`. Los syscalls no cambian de ABI.

Los módulos DNS/entorno, curl y X11 conservan sus dependencias nativas.
El cargador actual puede enlazarlas al importar el paquete; una aplicación
que solo use memoria también puede necesitar libc, libcurl y X11.

## windows

La carpeta `windows` es la API nativa de Windows para Bagron. Su módulo base
es `windows/modules/kernel32.bg`.

### `kernel32.bg`

`kernel32.bg` declara símbolos exportados por `kernel32.dll` mediante:

```bg
extern "system" "kernel32":
```

Esto usa directamente la ABI Microsoft x64 de Windows. No es una libc, no
declara `extern "C"` y no implementa wrappers C. Los helpers de alto nivel de
Bagron se implementan en `gui_window.bg`, `gui_events.bg`, `gui_controls.bg`,
`gui_drawing.bg`, `gui_dialogs.bg` y `gui_text.bg` sobre estas declaraciones
ABI.

### Variantes de texto

Las funciones `A` reciben texto ANSI mediante `char`; las funciones `W`
reciben unidades UTF-16 mediante `uint16`. `kernel32.bg` expone ambas variantes
sin convertir cadenas ni imponer una política de texto de alto nivel.
`GetFileAttributesA/W` y `MoveFileExA/W` completan las operaciones de rutas y
los flags de movimiento expuestos por el módulo.

### Límites

Este módulo cubre la base de archivos, handles, consola, procesos, tiempo y
depuración y memoria virtual. `windows/modules/memory.bg` ofrece wrappers
propios de Bagron para reservar, liberar, proteger y consultar regiones de
memoria sin depender de `malloc` ni de una libc.

Las regiones se exponen como el descriptor opaco `MEMORY_REGION`; la API no
filtra punteros crudos desde funciones propias de Bagron. `VirtualQuery` recibe
un buffer nativo proporcionado por el llamador porque su estructura depende del
layout de Windows x64. `release` requiere la dirección base retornada por
`allocate`, pasa tamaño cero con `MEM_RELEASE` y deja inválida la región al
tener éxito.

Los módulos `windows/modules/process.bg` y `windows/modules/time.bg` son la
primera capa de utilidades propias de Bagron sobre `kernel32.bg`. `process.trap`
termina el proceso mediante `ExitProcess`; no declara una nueva ABI ni depende
de la CRT.

`process.process_arg_count()` y `process.process_arg_copy()` consumen el
puente nativo de argumentos que entrega Bagron al proceso. El índice cero es
la ruta del ejecutable; la copia siempre termina en NUL, limita el resultado a
`capacity - 1` bytes y devuelve la cantidad copiada. Esta frontera no usa
`GetCommandLineA`, `CommandLineToArgvW` ni la CRT.

### Winsock

`windows/modules/sockets.bg` expone la ABI de `ws2_32.dll`, incluidos
`WSAStartup`, creación y cierre de sockets, envío, recepción y resolución de
direcciones. `WSADATA` conserva el layout de Windows x64; un `Socket` sólo se
marca cerrado cuando `closesocket` confirma éxito, para que un error pueda
gestionarse o reintentarse sin perder el handle.

No incluye syscalls internas de Windows, NT Native API, GUI, COM, registro ni
wrappers C.

### Integración de Net y WinHTTP

`windows/modules/winhttp.bg` declara la ABI pública de WinHTTP. Su conversión
de texto UTF-8 a UTF-16 usa `MultiByteToWideChar` de `kernel32.bg`, no una
supuesta exportación de WinHTTP. Los helpers públicos de `sockets.bg` incluyen
`OpenTcpHost`, que usa Winsock para resolver y conectar por TCP.

La nueva API debe compilarse y probarse en Windows x64. **No** se debe
publicar como `windows.lib` un paquete compilado en Linux si el empaquetador
produce una tabla de símbolos vacía para el target Windows.

### Extensiones de sockets para Net

`OpenTcpHost` recorre los candidatos de `getaddrinfo` en vez de usar
solo el primero, y libera los sockets fallidos. `ReuseAddress` configura
`SO_REUSEADDR` para listeners. El helper actual sigue utilizando
`connect` bloqueante: un timeout de recepción no basta para limitar el
tiempo de conexión.

La validación nativa de Windows x64 y la seguridad frente a reparse points
intermedios en rutas HTTP siguen pendientes; los checks de fuentes ejecutados
en Windows no equivalen a pruebas de ejecución.

### Integración con mmap

`windows/modules/memory.bg` expone `vm_map_rw`, `vm_unmap` y
`vm_protect` mediante `VirtualAlloc`, `VirtualFree` y `VirtualProtect`.
La región es privada y de lectura/escritura; se puede proteger como solo
lectura y restaurar. El respaldo nativo es Windows x64.

Estos helpers nuevos están listos en las fuentes, pero la compilación desde
Linux **no** verifica las exportaciones Windows: regenerar `windows.lib` y
probar las llamadas en una máquina Windows antes de declararlas compatibles.

### GUI nativa por DLL

La GUI para Windows se mantiene modular, sin poner todas las declaraciones
en `kernel32.bg` ni dentro de la biblioteca gráfica de alto nivel:

- `modules/user32.bg`: `RegisterClassExW`, `CreateWindowExW`,
  `GetMessageW`, `DispatchMessageW`, ventanas, controles básicos,
  mensajes, `BeginPaint`/`EndPaint` y estructuras Win32.
- `modules/gdi32.bg`: primitivas de dibujo, texto y recursos GDI.
- `modules/comctl32.bg`: inicialización de controles comunes e ImageList.
- `modules/kernel32.bg`: `GetModuleHandleW` y conversión UTF-8/UTF-16.

Las estructuras `POINT` y `RECT` tienen alineación de 4 bytes en
Win64; dentro de `MSG` y `PAINTSTRUCT` esto conserva los offsets ABI.
Los tamaños esperados en x64 son `MSG=48`, `PAINTSTRUCT=72` y
`WNDCLASSEXW=80`. Validar el layout con un ejecutable Windows antes de
declarar el soporte estable.

La biblioteca `windows` exporta los helpers `gui_window`, `gui_events`,
`gui_controls`, `gui_drawing`, `gui_dialogs` y `gui_text` sin crear una
segunda biblioteca GUI ni duplicar declaraciones `extern`. `guilib` queda
reservada como futura API multiplataforma.

El punto crítico pendiente es la entrada desde callbacks Win32 `WNDPROC`:
no basta con declarar `RegisterClassExW`; hay que validar la convención
Microsoft x64 y el lifetime de los callbacks Bagron en Windows.

### Ownership de memoria

`release(region)` consume el descriptor `MEMORY_REGION`: no puede reutilizarse
ni liberarse dos veces, incluso si Windows informa un fallo. Para desconfirmar
páginas conservando la reserva, la frontera raw `VirtualFree` mantiene su
contrato de préstamo; usa `release` para liberar una asignación completa.

## os

`os` ofrece una capa portátil de archivos y rutas sobre `windows` y
`linuxbl`. La API pública no expone flags, handles ni syscalls específicos
del target: esas formas permanecen como detalles privados de cada backend.

### Abrir archivos

`File` recibe una ruta NUL-terminada y opciones combinables:

Cada instancia administra un solo archivo. No copies sus campos internos
para crear otro propietario del mismo handle. `close()` es idempotente y
`Del` ejecuta la liberación pendiente mediante el destructor.

```bg
@unsafe
func example(path: char[]) int32:
    file: File = File(path, FileRead | FileWrite | FileCreate)
    if not file.is_open():
        return 1
    file.close()
    return 0
```

| Opción | Efecto |
| --- | --- |
| `FileRead` | Permite lectura. |
| `FileWrite` | Permite escritura. |
| `FileReadWrite` | Combina lectura y escritura. |
| `FileCreate` | Crea el archivo si no existe. |
| `FileExclusive` | Con `FileCreate`, falla si ya existe. |
| `FileTruncate` | Trunca el archivo al abrirlo; requiere escritura. |
| `FileAppend` | Hace que las escrituras se añadan al final; requiere escritura. |

Se requiere al menos una opción de acceso. `FileExclusive` exige
`FileCreate`; `FileTruncate` y `FileAppend` exigen `FileWrite`.

En Linux, los archivos creados usan modo `0666` antes de aplicar `umask`.
Windows usa rutas ANSI y permite compartir para lectura y escritura. Para
control específico de cada plataforma, utiliza directamente `windows` o
`linuxbl`.

### I/O y errores

`read_bytes` y `write_bytes` tienen el mismo contrato en ambos sistemas:
aceptan `count: usize`, escriben el resultado en `actual *: usize` y devuelven
`false` con `actual = 0` cuando fallan. El máximo transferible por operación
en Windows es `4_294_967_295` bytes por la ABI de `ReadFile` y `WriteFile`.

`opening_error()` y `closing_error()` devuelven `int64`: un código Win32
positivo en Windows o un `errno` positivo en Linux. `seek` usa
`FileSeekStart`, `FileSeekCurrent` y `FileSeekEnd`, todos de tipo `int32`.

Las funciones de rutas (`exists`, `is_dir`, `is_file`, `is_link`, `suffix`,
`is_absolute`, `basename_index`, `dirname_length` y `osup`) y las operaciones
de archivo/directorio mantienen también la misma firma pública en Windows y
Linux. Targets sin backend nativo conservan la forma de la API y devuelven un
fallo explícito.

### Metadatos y directorios

`stat(path)` devuelve un `FileInfo` portátil con `kind`, `size` y marcas de
tiempo Unix. `kind` usa `FileKindUnknown`, `FileKindFile`,
`FileKindDirectory`, `FileKindLink` o `FileKindOther`. Las marcas de creación
no disponibles en Linux valen cero.

`directory_entry(path, entry_index, name, actual)` devuelve la entrada
correspondiente al índice, omitiendo `.` y `..`, y devuelve su `FileInfo`.
La función vuelve a recorrer el directorio en cada consulta; esto mantiene la
API sin exponer handles ni buffers nativos y hace que cada llamada sea
reentrante.

### Operaciones y proceso

`create_directories(path)` crea los padres que falten. `copy_file(source,
target, options)` copia mediante los backends nativos; usa `FileCopyReplace`
para permitir reemplazar el destino. `replace_file(source, target)` aplica la
operación de reemplazo del sistema.

`File.truncate(length)` cambia el tamaño y conserva la posición actual;
`File.sync_data()` fuerza los datos al backend. El contexto de ejecución ofrece
`current_directory`, `set_current_directory`, `temporary_directory`,
`get_environment`, `set_environment`, `process_id`, `sleep_ms`,
`yield_thread` y `exit_process` con firmas portátiles.

## string

`string` ofrece operaciones ASCII sobre arrays de caracteres y buffers
terminados en `NUL`. Sus funciones públicas son `@unsafe` porque reciben
memoria del llamador. Sus implementaciones consultan `.<len>` y `.<size>`
del array; las llamadas solo necesitan los argumentos de la API.

### Entry module

La librería expone toda su API desde `main.bg`. El punto de entrada reúne la
inspección, comparación, búsqueda, copia, concatenación, clasificación ASCII,
transformaciones, trim, inversión, parseo decimal, alfabetos constantes y
codificación hexadecimal.

Los símbolos se consumen mediante el namespace de la librería:

```bg
library string as String

func example() int32:
    value: char[16] = "bagron"
    String.to_upper(value)
    if not String.equals_chain(value, "BAGRON"):
        return 1
    digits: chain = String.NumericString
    if digits[0] != "0":
        return 2
    return 0
```

Los alfabetos forman parte de la misma API. Sus constantes públicas
principales son:

| Grupo | Constantes |
| --- | --- |
| Numérico | `BinaryString`, `OctalString`, `NumericString`, `HexadecimalUpperString`, `HexadecimalLowerString`, `HexadecimalString` |
| Alfabético | `UppercaseAlphabetString`, `LowercaseAlphabetString`, `AlphabetString`, `AlphanumericString`, `Base36String` |
| Codificación | `Base64String`, `Base64UrlString`, `UrlSafeString` |
| Identificadores y símbolos | `IdentifierStartString`, `IdentifierPartString`, `SignString`, `HexadecimalMarkerString`, `SymbolString` |

### Contratos de texto

Las operaciones sobre `char[]` recorren hasta el primer `NUL` o hasta la
capacidad recibida. `copy`, `copy_chain`, `concat` y `concat_chain` no
truncan: si el destino no tiene espacio para el texto y su terminador,
ejecutan `trap()`.

Las funciones `trim_*`, `to_upper`, `to_lower`, `fill` y `reverse` modifican
el array en sitio. `parse_uint` y `parse_int` aceptan los dígitos decimales
iniciales y se detienen ante el primer carácter que no sea parte del número.

### `String` dinamica

`String` posee memoria nativa que crece geometricamente al añadir texto. Se
crea vacia, acepta texto UTF-8 mediante `append`, distingue bytes de caracteres
con `byte_len` y `len`, y copia a un array del llamador con `copy_to`:

```bg
library string as Strings
import { String } from Strings

@unsafe
func example() int32:
    value: String = String()
    text: char[16] = "Hola"
    if not value.append(text):
        return 1
    output: char[16]
    if not value.copy_to(output):
        return 2
    Del value
    return 0
```

`append` devuelve `false` si falla la reserva o si la entrada no es UTF-8
valida. `copy_to` devuelve `false` si el destino no tiene espacio para el
texto y su terminador. `clear` conserva la capacidad reservada; `close` la
libera y la instancia puede volver a usarse. La instancia es propietaria de su
memoria: no debe copiarse mientras viva y debe destruirse con `Del` al terminar
de usarla.

### Ejemplo

```bg
library string as String

@unsafe
func example() int32:
    value: char[16] = "  bagron  "
    String.to_upper(value)
    String.trim_whitespace(value)
    if not String.equals_chain(value, "BAGRON"):
        return 1
    zero: char = "0"
    digits: chain = String.NumericString
    if digits[0] != zero:
        return 2
    return 0
```

Los elementos de un array `chain` constante son `char`; para evitar que un
literal de texto se interprete como `chain` en una comparación, declara el
carácter esperado en una variable `char`.

## mem

La biblioteca `mem` proporciona operaciones de relleno, limpieza, copia,
movimiento, comparación y búsqueda en memoria propiedad del llamador.
Implementación 100% Bagron, sin libc, `malloc` ni dependencias del sistema.

### Contrato de seguridad

- Arrays compatibles: `buffer[]` y `byte[]`. Sus miembros de compilador
  `.<len>` y `.<size>` proporcionan la longitud y el tamaño del elemento.
- Los rangos se validan ANTES del acceso, comprobando
  `start <= length` y `count <= length - start` para evitar overflow.
- Un rango vacío en el extremo final es válido.
- `copy` y `copy_bytes` no admiten regiones solapadas; para mover bytes
  dentro del mismo arreglo se usan `move_within` y `move_bytes`.
- Las operaciones sobre `buffer[]` y `byte[]` no asignan ni liberan memoria.
  El llamador mantiene el ownership y utiliza `Del` donde corresponda.
- `Malloc(size)` y `Dealloc(address, size)` exponen mapeos de memoria
  lectura/escritura del sistema. Son `@unsafe`; `Malloc(0)` devuelve 0 y
  `Dealloc` devuelve si el mapeo se liberó. El llamador debe pasar el tamaño
  original y liberar cada dirección una sola vez.
- Las operaciones están marcadas `@unsafe`: validar longitudes no comprueba
  que los punteros sean válidos ni garantiza que el almacenamiento siga vivo.
- `zero` y `zero_bytes` no garantizan borrado seguro frente al optimizador.
  `equal` y `equal_bytes` no son comparaciones de tiempo constante.
- Bagron 1.1.4 exige tamaño constante al declarar `buffer[N]`. La memoria
  dinámica a partir de una capacidad calculada se deja para otra fase.

### API para buffer[]

| Función | Resultado |
| --- | --- |
| `fill(data, start, count, value)` | Rellenar; bool |
| `zero(data, start, count)` | Limpiar a cero; bool |
| `copy(dst, src, dst_start, src_start, count)` | Copiar sin alias; bool |
| `move_within(data, dst_start, src_start, count)` | Movimiento con solapamiento; bool |
| `equal(a, b, a_start, b_start, count)` | Igualdad; bool |
| `index_of(data, start, value)` | Índice o `length` si no aparece |
| `count_value(data, start, count, value)` | Coincidencias; cero si el rango es inválido |
| `reverse(data, start, count)` | Invertir en el mismo buffer; bool |

### Reserva explícita de memoria

`Malloc(size)` devuelve una dirección cruda (`usize`) o 0 si el tamaño es cero
o falla la reserva. `Dealloc(address, size)` devuelve `false` para argumentos
cero y propaga el resultado del sistema. Estas funciones no construyen un
`buffer[]` dinámico ni registran ownership: el código llamador debe convertir
la dirección con cuidado y liberar exactamente una vez.

### API para byte[]

`fill_bytes`, `zero_bytes`, `copy_bytes`, `move_bytes`, `equal_bytes`,
`index_of_bytes` y `reverse_bytes` son equivalentes para `byte[]`.

- `compare_bytes`: orden lexicográfico de octetos sin signo. Devuelve
  -1, 0 o 1; -2 si un rango es inválido.
- `into_buffer` copia de `byte[]` a `buffer[]`.
- `from_buffer` copia de `buffer[]` a `byte[]`.

Las llamadas reciben el array y los argumentos de la API; no se añaden
parámetros de longitud ni de tamaño del elemento.

### Ejemplo

```bg
clause System "auto"
clause Arch "auto"
library mem as Mem
import { fill, move_within, zero } from Mem

@unsafe
func main() int32:
    data: buffer[16] = 0
    result: int32 = 0
    if not fill(data, 0, 16, 65):
        result = 1
    if not move_within(data, 4, 0, 8):
        result = 2
    if not zero(data, 0, 4):
        result = 3
    Del data
    return result
```

### Empaquetado y tests

Con Bagron 1.1.4 o posterior:

```sh
python scripts/build_standard.py
bagron verify build/mem.lib
bagron inspect build/mem.lib
```

Después de instalar `mem.lib` en el directorio global de bibliotecas del
compilador:

```sh
bagron tests_aggressive/standard/fixtures/mem/main.bg -o test-mem
./test-mem
echo $?
```

El test termina con código 0 si todos los casos pasan. Verificado por ahora
en Linux x86_64, no todavía en Windows.

### Alcance

`mem` no adquiere ni libera memoria: todas sus funciones operan sobre
almacenamiento que el llamador ya posee o presta. Para regiones nativas con
vida propia se usa `mmap`, cuyo objeto `Mapping` documenta el cierre explícito,
la vista prestada y sus límites. Esta separación no convierte los punteros
crudos en seguros; las operaciones de `mem` siguen siendo `@unsafe`.

## mmap

`mmap` administra regiones anónimas y vistas de archivos de memoria virtual
proporcionadas por el sistema operativo. Complementa a `mem`: `mem` manipula
buffers que ya existen; `mmap` reserva, protege, mapea y libera páginas nativas.

Las implementaciones para **Linux x86_64** y **Windows x64** del paquete
`build/mmap.lib` se genera para el target del compilador que lo construye y
no usa `malloc` ni declara `extern` propias: consume `linuxbl` en Linux
y `windows` en Windows.

### API pública

`Mapping` es un objeto propietario de un único mapeo. Su constructor solo
inicializa el estado; la reserva se hace con `open(size)`.

| Método | Función |
| --- | --- |
| `open(bytes)` | Reserva páginas privadas anónimas en modo lectura/escritura |
| `open_file(path, bytes)` | Mapea un archivo existente en modo solo lectura |
| `is_open()` | Indica si la región está activa |
| `is_file_backed()` | Indica si la región proviene de un archivo |
| `size()` | Cantidad de bytes solicitados |
| `get(index, $byte)` | Lee un octeto, comprobando límites |
| `set(index, byte)` | Escribe un octeto en modo escritura |
| `read(target, start, count)` | Copia desde el mapeo a `byte[]` |
| `write(source, start, count)` | Copia desde `byte[]` al mapeo |
| `read_buffer(target, start, count)` | Copia al almacenamiento `buffer[]` |
| `write_buffer(source, start, count)` | Copia desde `buffer[]` |
| `fill(start, count, byte)` | Rellena con un octeto |
| `zero(start, count)` | Escribe ceros; no es borrado seguro |
| `move_within(dst, src, count)` | Movimiento solapado dentro del mismo mapeo |
| `readonly()` | Activa protección nativa de solo lectura |
| `readwrite()` | Restaura protección de lectura/escritura |
| `raw_address()` | Entrega una dirección prestada para interoperabilidad |
| `close()` | Libera la región; es idempotente si ya estaba cerrada |

Los accesos comprueban los rangos mediante `start <= size` y
`count <= size - start`. Una operación con tamaño cero en el extremo final
es válida. Los métodos devuelven `false` ante operaciones inválidas.

### Ejemplo

```bg
clause System "auto"
clause Arch "amd"

library mmap as MM
import { Mapping } from MM

@unsafe
func main() int32:
    region: Mapping = Mapping()
    if not region.open(4096):
        return 1

    if not region.set(0, 65):
        region.close()
        return 2

    letter: byte = 0
    if not region.get(0, $letter) || letter != 65:
        region.close()
        return 3

    if not region.readonly():
        region.close()
        return 4

    if not region.readwrite():
        region.close()
        return 5

    if not region.close():
        return 6
    return 0
```

### ABI nativas

- **Linux**: `linuxbl` implementa `vm_map_rw`, `vm_unmap` y
  `vm_protect` mediante las syscalls `mmap`, `munmap` y `mprotect`.
  `MAP_PRIVATE | MAP_ANONYMOUS` y `PROT_READ | PROT_WRITE` se utilizan
  inicialmente; el descriptor de archivo es `-1`.
- **Windows**: `windows/modules/memory.bg` implementa los mismos helpers
  mediante `VirtualAlloc`, `VirtualFree` y `VirtualProtect`.
- Se limita deliberadamente a **AMD64**. No se anuncia compatibilidad
  con ARM32, ARM64 o x86 de 32 bits todavía.

No se generan rutas nativas duplicadas dentro de `mmap`.

### Restricciones de ownership y seguridad

1. **No copies un `Mapping` abierto**: Bagron 1.1.4 no impone propiedad
   lineal sobre estas clases. Copiarlo puede duplicar la responsabilidad
   de liberar la misma dirección.
2. Cierra explícitamente con `close()`. El destructor intenta liberar
   la región como respaldo, pero no sustituye el control explícito de errores.
3. El puntero de `raw_address()` es **prestado**. No es válido después de
   `close()`, no debe liberarse por otra API y no verifica límites.
4. Los métodos `get` y `set` están marcados `@unsafe`: un puntero
   de salida inválido o la manipulación externa del mapeo puede causar fallos.
5. `readonly()` protege las páginas en el sistema operativo. La memoria
   se administra por páginas, aunque `size()` devuelve los bytes solicitados.
   La biblioteca no habilita memoria ejecutable (política RW/R).
6. `open_file()` usa vistas de solo lectura. El backend libera el descriptor o
   handle auxiliar después de crear la vista; `close()` libera la vista activa.
   No ofrece todavía sincronización, memoria compartida, resize ni borrado
   criptográfico seguro.
7. No se conservan automáticamente los códigos de error `errno`/Win32:
   las operaciones fallidas devuelven `false` o `0`.

### Construcción y pruebas

Requiere Bagron **1.1.4+** y las bibliotecas nativas de BagronLab
**regeneradas con los nuevos helpers `vm_*`**.

```sh
python3 scripts/build_mmap.py
bagron verify build/mmap.lib
bagron inspect build/mmap.lib

# Instalar mmap desde fuente para hacerlo accesible globalmente.
python scripts/build_standard.py

bagron tests_aggressive/standard/fixtures/mmap/main.bg -o build/test-mmap
./build/test-mmap
echo $?
```

El resultado esperado del test es el código de salida **0**. La suite pasó en
Windows x64 con Bagron 1.1.4 después de reconstruir `windows.lib` y `mmap.lib`;
la validación Linux conserva el mismo backend basado en syscalls.

### Próxima etapa

La siguiente etapa puede añadir sincronización, offsets alineados, vistas
parciales y errores nativos detallados.

## math

La biblioteca `math` amplía sus nueve módulos originales con operaciones de
estadística, aritmética entera, teoría de números, trigonometría inversa,
interpolación, geometría 3D, funciones hiperbólicas, exponenciales y
clasificación de valores IEEE-754.

**Estado:** `math` está disponible como paquete binario validado en
`build/math.lib`. Se mantienen los nombres y firmas públicos existentes de
`math 1.1.5`.
No se depende de libc, libm ni funciones nativas duplicadas: los algoritmos
nuevos están escritos en Bagron.

### Módulos

| Archivo | API principal |
| --- | --- |
| `basics.bg` | abs, fabs, min, max, clamp |
| `round.bg` | trunc, floor, ceil, round |
| `sqrt.bg` | sqrt, usqrt |
| `cbrt.bg` | cbrt, ucbrt |
| `pow.bg` | powi, powu |
| `consts.bg` | PI, EULER, TAU, HALF_PI y constantes |
| `trig.bg` | sin, cos, tan |
| `logs.bg` | exp, ln, log10 |
| `geo.bg` | hypot |
| `integers.bg` | gcd, lcm_checked, factorial_checked, is_prime, mul_mod, pow_mod, potencias de dos |
| `statistics.bg` | stats_mean, stats_variance, stats_sample_variance, stats_minmax |
| `inverse_trig.bg` | atan, atan2, asin_checked, acos_checked |
| `interpolation.bg` | lerp, inverse_lerp, saturate, smoothstep, smootherstep, remap |
| `angles.bg` | radians, degrees, normalize_angle, angle_delta |
| `geometry_ext.bg` | hypot3, distance2, distance3, dot2, cross2 |
| `hyperbolic.bg` | sinh, cosh, tanh |
| `exponentials.bg` | log2, log_base_checked, exp2, expm1, log1p_checked |
| `real_power.bg` | pow_real_checked |
| `floating.bg` | isnan, isinf, isfinite, signbit, copysign |
| `checked.bg` | sqrt_checked, ln_checked, log10_checked |

La API existente usa **double** cuando `ARCHB == 64` y **float** cuando
`ARCHB == 32`. Las funciones enteras nuevas operan con `uint64`
independientemente del tamaño de palabra. Las ramas de 32 y 64 bits
superaron la validación de fuente `lib1`, pero solo Linux x86_64 tuvo
pruebas de ejecución.

### Ejemplos

```bg
clause System "auto"
clause Arch "amd"
library math as Math
import { gcd, is_prime, stats_mean, sqrt_checked } from Math

@unsafe
func main() int32:
    if gcd(24, 18) != 6:
        return 1
    if not is_prime(97):
        return 2

    data: double[4]
    data[0] = 1.0
    data[1] = 2.0
    data[2] = 3.0
    data[3] = 4.0

    average: double = 0.0
    if not stats_mean(data, $average):
        return 3

    root: double = 0.0
    if not sqrt_checked(81.0, $root):
        return 4
    return 0
```

Las funciones consultan `.<len>` y `.<size>` del array; el llamador no
añade estos metadatos como argumentos. Para `stats_*`, el tamaño del elemento
debe corresponder a `float` (4) o `double` (8), y el arreglo no debe estar
vacío. La varianza poblacional divide por `n`; la muestral por `n-1`
y requiere al menos dos elementos.

### Dominios, overflow y precisión

- `sqrt_checked`, `ln_checked`, `log10_checked`, `asin_checked`,
  `acos_checked`, `log_base_checked` y `pow_real_checked` indican
  errores de dominio con `false`; dejan la salida intacta cuando fallan.
- **Compatibilidad:** `sqrt(x)` sigue devolviendo 0 para valores negativos
  y `ln(x)` sigue devolviendo 0 para argumentos no positivos. No alteramos
  esos contratos históricos en una versión menor. Usar las variantes
  `*_checked` cuando se necesite distinguir errores de resultados válidos.
- `pow_real_checked` admite bases no negativas; define `0^0 = 1`,
  rechaza `0` a exponentes negativos y no informa por separado el overflow
  flotante de `exp`. Bases negativas con exponentes enteros deben usar
  `powi`.
- `factorial_checked` admite 0 a 20 y detecta overflow de `uint64`.
  `lcm_checked` y `next_power_of_two_checked` informan de overflow.
  `powu` conserva las reglas de overflow unsigned del lenguaje.
- `mul_mod` y `pow_mod` evitan overflow intermedio. Modulo 0 o 1
  devuelven 0. `is_prime` usa Miller-Rabin determinista con siete bases
  para el dominio completo `uint64`; no es una primitiva criptográfica
  de tiempo constante.
- `isfinite`, `isinf`, `signbit` y `copysign` usan el layout IEEE-754
  binario de `float` y `double`. `copysign` preserva el signo de cero.
- `expm1` y `log1p_checked` tienen series especiales cerca de cero;
  para magnitudes grandes reutilizan `exp` y `ln`.
- `atan2(0,0)` se define como 0 en esta biblioteca; no afirma todas las
  reglas de ceros con signo de la biblioteca estándar C.
- `smoothstep` y `smootherstep` devuelven 0 si `edge0 >= edge1`.
  `normalize_angle` pierde precisión para entradas extremadamente grandes.
- Los algoritmos de Taylor/Newton continúan siendo aproximaciones: no se
  promete redondeo correcto IEEE-754 para todo el rango representable.
  Las funciones que contienen NaN pueden propagarlo de distintas maneras;
  los arrays de estadísticas no filtran valores NaN.

### Correcciones a funciones existentes

- `usqrt(UINT64_MAX)` y `usqrt(UINT32_MAX)` ahora utilizan un máximo
  seguro en la búsqueda binaria; antes podían alcanzar un divisor cero
  y provocar una excepción aritmética en el código generado.
- `sqrt`, `cbrt`, `exp` y `trunc` manejan explícitamente infinitos.
  `trunc` conserva `-0.0`.
- Constantes tipadas `QUARTER_PI` y `ATAN_HALF` mejoran la precisión
  de la trigonometría inversa y evitan la promoción de literales sin tipo.
- `pow.bg` existente se deja intacto; mantiene su implementación y
  cambios más recientes en el repositorio.

### Compilar y probar

Requiere Bagron 1.1.4 o posterior.

```sh
python3 scripts/build_math.py
bagron verify build/math.lib

# Después de instalar math.lib actualizado en las libs del compilador:
bagron tests_aggressive/standard/fixtures/math/main.bg -o build/math-check
./build/math-check

bagron tests_aggressive/standard/fixtures/math/numeric.bg -o build/math-numeric
./build/math-numeric
```

Los ejecutables devuelven `0` cuando todas las comprobaciones pasan;
de lo contrario devuelven el identificador del caso fallido. Las pruebas
locales incluyeron **121 comparaciones numéricas** con referencias de Python
y suites adicionales de dominios, overflow e infinitos en Linux x86_64.

La compilación `lib1` se comprobó para rutas de fuente 64 y 32 bits.
La ejecución Windows y 32-bit nativa está pendiente, así como benchmarks
comparativos y pruebas amplias con sanitizadores.

El hash del artefacto y su versión publicada se mantienen en
`discentra_central/manifest.json` junto al binario de `build/`.

## x11gui

`x11gui` es el backend de interfaz gráfica **X11** para Bagron. Está separado
de los helpers GUI de `windows`, su equivalente Windows. El nombre `guilib` continúa
reservado para una futura fachada multiplataforma.

Estado: **paquete validado en Linux x86_64**. Se han compilado y ejecutado
las pruebas de dibujo, botones y cierre en Xvfb. `linuxbl.lib` y
`x11gui.lib` están disponibles en `build/`.

### Arquitectura

```text
BagronLab/
├── linuxbl/
│   └── modules/
│       ├── x11_display.bg  # XOpenDisplay, ventanas y WM_DELETE_WINDOW
│       ├── x11_events.bg   # XPending, XNextEvent, XEvent y eventos
│       └── x11_draw.bg     # GC, líneas, rectángulos y texto
└── x11gui/
    ├── main.bg             # library linuxbl as XNative
    └── modules/
        ├── window.bg       # Window: display, ventana, GC y cierre
        ├── events.bg       # Tipo de evento y solicitudes de repintado
        ├── keyboard.bg     # KeySym, teclas especiales y modificadores
        ├── drawing.bg      # Dibujo inmediato
        └── controls.bg     # Botón dibujado y hit-testing
```

**Ningún archivo de `x11gui` declara `extern c`.** Toda la frontera
externa vive en `linuxbl`, que enlaza con `libX11.so.6`.

Xlib pertenece al ecosistema **X.Org**, no es una API propia de GNU ni una
syscall Linux. Requiere un servidor X11 accesible a través de `DISPLAY`.
Puede funcionar sobre XWayland si está disponible; no implementa todavía
el protocolo Wayland nativo.

### API de Window

| Método/campo | Comportamiento |
| --- | --- |
| `Window()` | Inicializa los recursos sin abrir un display |
| `open(title, width, height)` | Crea ventana y GC; `false` si falla |
| `poll()` | Un evento sin bloqueo; 0 si no hay |
| `wait()` | Bloquea eficientemente hasta un evento |
| `pointer_x`, `pointer_y` | Últimas coordenadas de `ButtonPress` |
| `last_keycode` | Código físico X11 de la última tecla recibida |
| `last_keysym` | Símbolo lógico (según el layout y modificadores) |
| `last_modifiers` | Bits de Shift/Ctrl/Mod1/Lock |
| `last_character` | Primer byte traducido de `XLookupString` como `uint8`; 0 si no hay |

| `black_pixel`, `white_pixel` | Pixeles nativos de pantalla |
| `display_id`, `window_id`, `gc_id` | Handles prestados para dibujar |
| `close()` | Libera GC, ventana y conexión; cierre repetido permitido |

Los códigos principales: `X11_EXPOSE=12`, `X11_BUTTON_PRESS=4`,
`X11_CLIENT_MESSAGE=33`, y `X11_CLOSE_REQUEST=1001` (código interno
para un `WM_DELETE_WINDOW` válido). `is_close_request`,
`should_repaint` e `is_click` ayudan a interpretar eventos.

La biblioteca también ofrece `line`, `rectangle`, `fill_rectangle`,
`text`, `draw_button` e `hit_test`.

`draw_button` dibuja un control en X11 y `hit_test` comprueba el clic;
Xlib **no** ofrece un widget nativo de botón por defecto. El soporte de texto
en esta etapa es de un byte (ASCII/Latin-1), no renderizado Unicode completo.

### Ejemplo interactivo

El ejemplo está en
[`examples/x11gui/main.bg`](../examples/x11gui/main.bg).
Crea una ventana con el botón «Salir», dibuja con `XDrawRectangle`,
`XFillRectangle` y `XDrawString`, y termina al pulsar el botón o cerrar
la ventana. El bucle usa `wait()` para no sondear continuamente.

### Construcción

Requisitos: Linux AMD64, Bagron 1.1.4 o posterior,
`libX11.so.6`, un servidor X11/XWayland, y una versión de
`linuxbl.lib` **regenerada desde los fuentes nuevos**:

```sh
bagron library --v1 linuxbl -o build/linuxbl.lib --name linuxbl --version 1.1.10
bagron verify build/linuxbl.lib

# Instalar primero linuxbl.lib actualizado en la instalación de Bagron.
python3 scripts/build_x11gui.py
bagron verify build/x11gui.lib

# Instalar x11gui.lib para la prueba de un consumidor externo.
bagron tests_aggressive/standard/fixtures/x11gui/smoke.bg -o build/x11gui-check
xvfb-run -a ./build/x11gui-check
```

La versión `1.1.10` de `linuxbl` es la que corresponde al paquete validado
en `build/`. Instala primero esa biblioteca y después `x11gui.lib` para probar
un consumidor externo.

El enlace en Bagron 1.1.4 para ELF Linux requiere actualmente el ajuste PIC
local conocido del backend LLVM. Este repositorio no aplica ese parche al
compilador.

### Validación realizada

- Paquete fuente `lib1` de las nuevas funciones Xlib: generado y verificado.
- Paquete fuente `lib1` de `x11gui`: generado y verificado.
- Ejecutable ELF Linux x86_64 creado y ejecutado con Xvfb: salida 0.
- Repintado tras `Expose`: líneas, rectángulos y texto.
- `ButtonPress`: lectura de coordenadas y `hit_test` correcta.
- `WM_DELETE_WINDOW`: mensaje `ClientMessage` procesado y cierre limpio.
- Botón dibujado con `draw_button`: prueba de ejecución correcta.

### Límites y pendientes

- **Ownership:** no copiar objetos `Window` abiertos: Bagron 1.1.4 no
  garantiza propiedad lineal. Cerrar explícitamente; el destructor es respaldo.
- Los handles expuestos son prestados e inválidos después de `close()`.
- Xlib no se inicializa para acceso concurrente con `XInitThreads`; cada
  `Window` debe utilizarse en su hilo propietario.
- El servidor X puede informar errores de forma asíncrona: una llamada de
  dibujo que devuelve `true` solo confirma que se enviaron comandos.
- La implementación recibe eventos de una ventana principal por instancia.
  El transporte de eventos multi-ventana, entrada Unicode y drag-and-drop
  queda para versiones futuras.
- Accesibilidad, fuentes Unicode, scaling DPI, compositor Wayland nativo,
  controles complejos y respaldo Wayland quedan pendientes.

### Teclado

`X11PollInput` y `X11WaitInput` son nuevas operaciones de
`linuxbl/modules/x11_events.bg`. Mantienen las operaciones anteriores
`X11PollEvent` y `X11WaitEvent` para compatibilidad. El backend selecciona
ambas máscaras `KeyPressMask` y `KeyReleaseMask` al abrir la ventana.

Después de `kind = app.wait()` o `app.poll()`, comprobar:

```bg
if is_key_press(kind):
    if app.last_keysym == KEY_ESCAPE:
        break
```

Para procesar liberaciones se puede utilizar `is_key_release(kind)`, y
para modificadores `has_shift(app.last_modifiers)`. Para un
ejemplo completo compilable consulta
[`examples/x11gui/keyboard.bg`](../examples/x11gui/keyboard.bg).

- `last_keycode`: código físico del servidor X11 (`unsigned int`).
- `last_keysym`: símbolo lógico (`unsigned long`): `KEY_ESCAPE`,
  `KEY_RETURN`, `KEY_LEFT`, `KEY_RIGHT`, etc.
- `last_modifiers`: máscara numérica al ocurrir el evento. Helpers
  `has_shift`, `has_control`, `has_alt` (Mod1, generalmente Alt).
- `last_character`: primer byte devuelto por `XLookupString` como
  `uint8` (por ejemplo 97 para `a`, 65 para `A`); 0 si no hay byte.
  No representa texto UTF-8 de varios bytes.

La interpretación sigue el mapa de teclado del servidor X11. No hay soporte
completo de métodos de entrada, texto Unicode/UTF-8, composición, XIM ni IME.
Un `KeySym` puede existir aunque no produzca carácter. Los eventos
`KeyRelease` pueden ocurrir durante autorepetición según la configuración
X11. Los campos `last_*` se conservan hasta otro evento de teclado y se
limpian al cerrar/abrir una ventana.

Probado en Linux x86_64 con Xvfb: pulsación de `a`, liberación,
`Shift+A`, `Escape` y `b` mediante `poll()`. También se ejecutaron las
pruebas anteriores de ventana, clic y cierre, sin regresiones.
