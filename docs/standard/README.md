# standard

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

## Selección de plataforma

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

## Distribución e instalación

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
La suite 0.1.1 requiere un compilador con inferencia de generics, `type_is` y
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

## Responsabilidades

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

### Archivos y rutas

`os/modules/path.bg` analiza y normaliza rutas sin abrir descriptores. Las
operaciones que modifican el sistema de archivos viven en
`os/modules/file.bg`: la clase `File` abre, lee, escribe, reposiciona, sincroniza
y cierra recursos nativos; las funciones auxiliares crean, renombran y eliminan
archivos o directorios.

Los paquetes `windows.lib`, `linuxbl.lib` y `androidlib.lib` son componentes
individuales del grupo y se regeneran desde sus directorios de fuentes.

## Targets portables de `io` y `string`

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
