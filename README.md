# Audio Transcriber

CLI local-first para obtener transcripciones de vídeos de YouTube y archivos de audio. Primero recupera subtítulos existentes; cuando no los hay, descarga solo
la pista de audio y ejecuta Faster Whisper localmente. No utiliza servicios de
transcripción de pago.

## Requisitos e instalación de herramientas

- Python 3.11 o posterior (este lock limita el máximo compatible a Python
  3.14, porque `youtube-transcript-api` declara soporte hasta `<3.15`).
- [Poetry 2.x](https://python-poetry.org/docs/#installation), gestor del entorno
  y dependencias del proyecto.
- GNU Make, necesario solo para los comandos de conveniencia. En Debian/Ubuntu:
  `sudo apt-get install make`. En macOS puede usarse `brew install make`.
  En Windows 11 puede instalarse [MSYS2](https://www.msys2.org/) y ejecutar
  `pacman -S make` en su terminal; también puede usarse WSL.
- FFmpeg disponible en `PATH`. En Debian/Ubuntu: `sudo apt-get install ffmpeg`;
  en macOS: `brew install ffmpeg`. En Windows use la página oficial de
  [descargas de FFmpeg](https://ffmpeg.org/download.html), que enlaza builds
  mantenidos por terceros; agregue su carpeta `bin` a `PATH`. Confirme la
  instalación con `ffmpeg -version`.

Para instalar Poetry, siga su [guía oficial de instalación](https://python-poetry.org/docs/#installation).
Después de instalar las herramientas del sistema, desde la raíz del proyecto:

```bash
poetry install
cp .env.example .env
poetry run transcriber --help
```

En Windows copie `.env.example` manualmente como `.env` si no dispone del
comando `cp`. Los modelos se descargan bajo demanda y se guardan en la caché
local de Hugging Face/Faster Whisper; la aplicación no los elimina.

## Uso de la CLI

```bash
poetry run transcriber youtube 'https://www.youtube.com/watch?v=VIDEO_ID'
poetry run transcriber youtube 'https://youtu.be/VIDEO_ID' --language es --output ./transcriptions
poetry run transcriber file audio.mp3 --model medium --device cuda
poetry run transcriber transcribe audio.mp3 --format srt --overwrite
poetry run transcriber youtube 'https://youtu.be/VIDEO_ID' --force-whisper
```

`transcribe` detecta automáticamente si la entrada es una URL o un archivo.
Las opciones principales son `--language` (`auto` por defecto), `--model`,
`--device` (`auto`, `cpu` o `cuda`), `--compute-type`, `--output`, `--format`
(`txt` o `srt`), `--force-whisper`, `--overwrite` y `--verbose`.
Los subtítulos de YouTube mantienen sus marcas temporales originales. Un SRT
solo se escribe cuando hay marcas temporales reales; no se inventan tiempos.

## Make

```bash
make help
make install
make transcribe INPUT='https://youtu.be/VIDEO_ID'
make transcribe INPUT='audio.mp3' MODEL=medium DEVICE=cuda
make transcribe INPUT='audio.mp3' ARGS='--verbose --format srt'
make test
make lint
make typecheck
make check
make info
make clean
```

Para obtener los subtítulos en español y reemplazar una transcripción existente:

```bash
make transcribe INPUT='https://www.youtube.com/watch?v=9y9VDeFzyTE' ARGS='--language es --overwrite'
```

Make pasa la entrada como dato de entorno a un helper Python y no la interpola
en una orden de shell. `ARGS` se divide con reglas `shlex` y se pasa como
argumentos de proceso. `clean` elimina únicamente cachés Python, cobertura y
salidas de compilación; no borra transcripciones, modelos, `.env` ni entornos
virtuales.

## Configuración

Las opciones CLI explícitas tienen prioridad, seguidas de variables de entorno,
`.env` y valores predeterminados.

| Variable | Predeterminado | Descripción |
|---|---|---|
| `TRANSCRIBER_LANGUAGE` | `auto` | Código de idioma o detección automática |
| `TRANSCRIBER_MODEL` | `small` | `tiny`, `base`, `small`, `medium`, `large-v3` o `turbo` |
| `TRANSCRIBER_DEVICE` | `auto` | `auto`, `cpu` o `cuda` |
| `TRANSCRIBER_COMPUTE_TYPE` | `auto` | Precisión compatible con el dispositivo |
| `TRANSCRIBER_OUTPUT_DIR` | `./transcriptions` | Directorio de resultados |
| `TRANSCRIBER_VAD_FILTER` | `true` | Filtrado de silencios por VAD |
| `TRANSCRIBER_LOG_LEVEL` | `INFO` | Nivel de logging |
| `TRANSCRIBER_MODEL_CACHE` | caché local | Directorio de caché de modelos |

La resolución Poetry actual emplea Faster Whisper 1.2.1 y CTranslate2 4.8.4.
Según la [documentación oficial de Faster Whisper](https://github.com/SYSTRAN/faster-whisper#requirements),
la GPU requiere cuBLAS para CUDA 12 y cuDNN 9 para CUDA 12; la aceleración CPU
no requiere bibliotecas NVIDIA. Consulte las guías del proveedor para
[instalar CUDA en Linux](https://docs.nvidia.com/cuda/cuda-installation-guide-linux/),
[instalar cuDNN](https://docs.nvidia.com/deeplearning/cudnn/installation/) y
confirmar la compatibilidad del driver y la GPU. La versión exacta del driver
depende del sistema y del hardware; esta aplicación no instala drivers ni CUDA.

En modo `auto`, se comprueba si CTranslate2 reconoce tipos de cómputo CUDA. Si
CUDA no está disponible se utiliza CPU y se registra el motivo. Si el trabajo
CUDA falla incluso durante la evaluación diferida de segmentos, se vuelve a
intentar en CPU. `--device cuda` es explícito y falla con un error visible, sin
fallback silencioso. `auto` selecciona `float16` en CUDA e `int8` en CPU salvo
que se configure `compute_type`.

## Subtítulos y Whisper

Los subtítulos existentes suelen ser más rápidos y no requieren cargar un
modelo, aunque pueden tener errores o no existir en el idioma solicitado.
`--force-whisper` ignora las leyendas y realiza una transcripción nueva. La
transcripción Whisper se ejecuta localmente; los modelos se descargan de forma
explícita por Faster Whisper la primera vez que se solicitan.

Los nombres de salida se sanean para Windows y POSIX. No se sobrescribe ningún
archivo existente salvo que se indique `--overwrite`. La descarga temporal de
audio de YouTube se elimina incluso si falla la transcripción.

## Solución de problemas

- **FFmpeg no encontrado:** instale FFmpeg y confirme que `ffmpeg` funciona
  desde la misma terminal.
- **YouTube bloquea la solicitud:** compruebe acceso legítimo desde su red; los
  errores de conexión y restricciones no se ocultan ni se tratan como ausencia
  de subtítulos.
- **CUDA/cuDNN incompatible:** use `--device cpu` o instale las versiones
  compatibles con Faster Whisper/CTranslate2. En `auto` se registra el fallback.
- **Memoria GPU insuficiente:** pruebe `--model small` o `--device cpu`.
- **Salida existente:** elija otro directorio o añada `--overwrite` de forma
  intencional.
