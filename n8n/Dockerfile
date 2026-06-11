# =============================================================
# Essenz Notifications — n8n personalizado
#
# Extiende la imagen oficial de n8n para que, al levantar el
# contenedor, se instale automáticamente el nodo comunitario
# n8n-nodes-opencode directamente desde GitHub:
#   https://github.com/ssccio/n8n-nodes-opencode
#
# La instalación se hace en el ENTRYPOINT (no solo en build) porque
# ~/.n8n se monta como volumen y taparía cualquier cosa instalada
# en esa ruta durante el build de la imagen.
# =============================================================
FROM n8nio/n8n:latest

# Nota: la imagen oficial es Alpine "endurecida" (sin apk), pero ya
# incluye git y npm, que es todo lo que el entrypoint necesita para
# instalar el paquete desde GitHub.
USER root

COPY docker-entrypoint-custom.sh /docker-entrypoint-custom.sh
RUN chmod +x /docker-entrypoint-custom.sh

USER node

ENTRYPOINT ["/docker-entrypoint-custom.sh"]
