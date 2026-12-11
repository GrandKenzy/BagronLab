# mem 0.1.0 — Buffers y memoria portable

La biblioteca `mem` proporciona operaciones de relleno, limpieza, copia,
movimiento, comparación y búsqueda en memoria propiedad del llamador.
Implementación 100% Bagron, sin libc, `malloc` ni dependencias del sistema.

## Contrato de seguridad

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

## API para buffer[]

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

## Reserva explícita de memoria

`Malloc(size)` devuelve una dirección cruda (`usize`) o 0 si el tamaño es cero
o falla la reserva. `Dealloc(address, size)` devuelve `false` para argumentos
cero y propaga el resultado del sistema. Estas funciones no construyen un
`buffer[]` dinámico ni registran ownership: el código llamador debe convertir
la dirección con cuidado y liberar exactamente una vez.

## API para byte[]

`fill_bytes`, `zero_bytes`, `copy_bytes`, `move_bytes`, `equal_bytes`,
`index_of_bytes` y `reverse_bytes` son equivalentes para `byte[]`.

- `compare_bytes`: orden lexicográfico de octetos sin signo. Devuelve
  -1, 0 o 1; -2 si un rango es inválido.
- `into_buffer` copia de `byte[]` a `buffer[]`.
- `from_buffer` copia de `buffer[]` a `byte[]`.

Las llamadas reciben el array y los argumentos de la API; no se añaden
parámetros de longitud ni de tamaño del elemento.

## Ejemplo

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

## Empaquetado y tests

Con Bagron 1.1.4 o posterior:

```sh
bagron library --v1 mem -o build/mem.lib --name mem --version 0.1.0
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

## Alcance

`mem` no adquiere ni libera memoria: todas sus funciones operan sobre
almacenamiento que el llamador ya posee o presta. Para regiones nativas con
vida propia se usa `mmap`, cuyo objeto `Mapping` documenta el cierre explícito,
la vista prestada y sus límites. Esta separación no convierte los punteros
crudos en seguros; las operaciones de `mem` siguen siendo `@unsafe`.
