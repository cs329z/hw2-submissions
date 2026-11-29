# Starting environment for scan-to-cad-bracket: headless FreeCAD 0.20.2 + numpy.
# Base image and FreeCAD package are pinned so every build is identical.
FROM debian:bookworm-slim@sha256:e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        freecad-python3=0.20.2+dfsg1-4+deb12u1 \
        python3-numpy=1:1.24.2-1+deb12u1 \
    && rm -rf /var/lib/apt/lists/* \
    # Let plain `python3` import FreeCAD, Part, Mesh, ...
    && echo /usr/lib/freecad/lib > /usr/lib/python3/dist-packages/freecad.pth

WORKDIR /app
COPY scan/bracket.stl /app/scan/bracket.stl
