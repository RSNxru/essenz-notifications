#!/bin/sh
# =============================================================
# Entrypoint personalizado de n8n.
#
# Garantiza que el nodo comunitario n8n-nodes-opencode esté
# instalado y COMPILADO en ~/.n8n/nodes (la ruta que n8n escanea
# al arrancar para cargar nodos comunitarios), y luego delega en
# el entrypoint oficial de la imagen.
#
# ¿Por qué clonar y compilar en vez de `npm install <git-url>`?
# El repo no publica dist/ ni define un script `prepare`, y su
# package.json declara files=["dist","credentials"]: un install
# directo desde git llega sin código compilado y sin fuentes
# para compilarlo. Por eso: clonar -> build -> npm pack ->
# instalar el tarball resultante (que ya incluye dist/).
#
# Es idempotente: si el nodo ya está compilado en el volumen,
# no hace nada.
# =============================================================
set -e

NODES_DIR="/home/node/.n8n/nodes"
PACKAGE_NAME="n8n-nodes-opencode"
REPO_URL="https://github.com/ssccio/n8n-nodes-opencode.git"
PACKAGE_DIR="$NODES_DIR/node_modules/$PACKAGE_NAME"

mkdir -p "$NODES_DIR"
cd "$NODES_DIR"

# package.json mínimo si es la primera vez que arranca el volumen
if [ ! -f package.json ]; then
    npm init -y > /dev/null 2>&1
fi

if [ ! -d "$PACKAGE_DIR/dist" ]; then
    echo ">> [essenz] Instalando y compilando $PACKAGE_NAME desde GitHub..."

    BUILD_DIR="/tmp/build-$PACKAGE_NAME"
    rm -rf "$BUILD_DIR"
    git clone --depth 1 "$REPO_URL" "$BUILD_DIR"

    cd "$BUILD_DIR"
    # --include=dev es imprescindible: la imagen de n8n define
    # NODE_ENV=production y sin el flag npm omite typescript/tsc
    npm install --include=dev --no-audit --no-fund
    npm run build
    TARBALL="$BUILD_DIR/$(npm pack --silent)"

    cd "$NODES_DIR"
    npm install --no-audit --no-fund "$TARBALL"
    rm -rf "$BUILD_DIR"

    echo ">> [essenz] Nodo $PACKAGE_NAME instalado correctamente."
else
    echo ">> [essenz] Nodo $PACKAGE_NAME ya instalado; omitiendo."
fi

# Entrypoint oficial de la imagen n8nio/n8n
exec /docker-entrypoint.sh "$@"
