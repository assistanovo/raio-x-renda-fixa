#!/bin/sh
# Rode depois de mudar o site: atualiza a versão para os celulares recarregarem sozinhos.
V=$(date +%s); echo "$V" > docs/versao.txt
sed -i "s/const VERSAO='[0-9]*'/const VERSAO='$V'/" docs/index.html
