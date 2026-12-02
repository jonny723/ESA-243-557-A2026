#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
bin=$(mktemp /tmp/esa-t10.XXXXXX)
trap 'rm -f "$bin"' EXIT
gcc -std=c11 -Wall -Wextra -Werror -Itests/t10/mock -Istm32_haut/Core/Inc stm32_haut/Core/Src/bras.c stm32_haut/Core/Src/bras_can.c tests/t10/test_bras_can.c -o "$bin"
"$bin"
python3 -m unittest discover -s tests/t10 -p 'test_*.py'
