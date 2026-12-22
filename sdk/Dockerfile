# The SDK's image: where the catalog builds every app, and where a maker can
# build one to get the same bytes. .github/workflows/sdk-image.yml builds
# it and prints its digest, which sdk-image.txt then names.
#
#     docker build -f sdk/Dockerfile \
#         --build-arg BASE=debian@sha256:<digest of a bookworm-slim> \
#         --build-arg FIRMWARE_COMMIT=<a commit of ZyperOS> \
#         -t zyperos-apps-sdk sdk
#
# What is in it, and where tools/build-app and tools/shots expect it:
#
#   /opt/zyperos            the parts of the ZyperOS repository at that
#                           commit that `zyper` needs: sdk/ (the header, the
#                           library's source, the facts of each handheld,
#                           bin/zyper), the manifest's reader, the system's
#                           typefaces
#   /opt/zyperos/sdk/build  libzyper for the image's own CPU, for `zyper run`
#                           (pictures of an app), and the manifest's reader
#   ZYPER_CC, ZYPER_SYSROOT the compiler for the handhelds and the folder
#                           with their SDL2 and SDL2_ttf, as `zyper build
#                           --device` reads them
#   zyper                   on the PATH
#
# THE COMPILER IS A STAND-IN. A handheld's own compiler and libraries are
# the ones its ZyperOS image is built with: Buildroot's toolchain
# (aarch64-buildroot-linux-gnu-gcc) and its sysroot, with the image's glibc,
# SDL2 2.32 and SDL2_ttf. Today they exist only inside the build of a
# ZyperOS image (plastron's host/ folder, hours of Buildroot), and no
# release publishes them. What is missing is that one file: a ZyperOS
# release asset with host/bin's compiler and host/aarch64-buildroot-linux-gnu/
# sysroot, a few hundred MB, with its SHA-256 in the release's SHA256SUMS.
# When it exists, give it here as TOOLCHAIN_URL and TOOLCHAIN_SHA256 and this
# file uses it; nothing else changes.
#
# Until then the image builds with Debian's own: gcc for aarch64 and
# Debian 12's SDL2 (2.26) and SDL2_ttf for arm64. A program built with them
# asks for an older glibc and an older SDL2 than any ZyperOS image has, so it
# starts on a handheld; but it was not compiled against the headers of the
# SDL2 it will run with, and a pack built here is not the bytes the real
# toolchain makes. Good for trying the catalog's path. Not what the store
# should publish.
ARG BASE=debian:bookworm-slim
FROM ${BASE}

ARG FIRMWARE_REPO=https://github.com/tarikbc/ZyperOS
ARG FIRMWARE_COMMIT
ARG TOOLCHAIN_URL=
ARG TOOLCHAIN_SHA256=

# The tools `zyper` asks for (a C compiler, make, pkg-config, python3,
# mksquashfs and unsquashfs), SDL2 and SDL2_ttf for the image's own CPU, and
# the stand-in: Debian's compiler for aarch64 with arm64's SDL2
RUN set -eu; \
    dpkg --add-architecture arm64; \
    apt-get update; \
    cross=gcc-aarch64-linux-gnu; \
    [ "$(dpkg --print-architecture)" != arm64 ] || cross=; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ca-certificates curl git make gcc libc6-dev pkg-config python3 squashfs-tools xz-utils \
        libsdl2-dev libsdl2-ttf-dev \
        $cross libsdl2-dev:arm64 libsdl2-ttf-dev:arm64; \
    rm -rf /var/lib/apt/lists/*

# ZyperOS at one commit, and of it only what zyper needs
RUN set -eu; \
    [ -n "${FIRMWARE_COMMIT:-}" ] || { echo "FIRMWARE_COMMIT is not set: the commit of ZyperOS the SDK is taken from" >&2; exit 1; }; \
    git init -q /tmp/zyperos; \
    git -C /tmp/zyperos fetch -q --depth 1 "$FIRMWARE_REPO" "$FIRMWARE_COMMIT"; \
    git -C /tmp/zyperos checkout -q --detach FETCH_HEAD; \
    [ "$(git -C /tmp/zyperos rev-parse HEAD)" = "$FIRMWARE_COMMIT" ]; \
    mkdir -p /opt/zyperos/src /opt/zyperos/tools /opt/zyperos/design; \
    cd /tmp/zyperos; \
    cp -R sdk /opt/zyperos/sdk; \
    cp -R design/fonts /opt/zyperos/design/fonts; \
    cp src/zypack.c src/zypack.h /opt/zyperos/src/; \
    cp tools/zypack-check.c /opt/zyperos/tools/; \
    cp LICENSE NOTICE /opt/zyperos/; \
    echo "$FIRMWARE_COMMIT" > /opt/zyperos/COMMIT; \
    rm -rf /tmp/zyperos

# The library and the manifest's reader for the image's own CPU, built once
# here: an app's build runs as a user who cannot write /opt
RUN set -eu; \
    make -C /opt/zyperos/sdk build/libzyper.a build/fonts/menu.ttf; \
    cc -std=gnu11 -O1 -D_GNU_SOURCE -I/opt/zyperos/src -o /opt/zyperos/sdk/build/zypack-check \
        /opt/zyperos/tools/zypack-check.c /opt/zyperos/src/zypack.c; \
    ln -s /opt/zyperos/sdk/bin/zyper /usr/local/bin/zyper

# ---- The compiler for the handhelds --------------------------------------
# /opt/zyper-cc is the compiler and /opt/zyper-sysroot the folder whose
# usr/include/SDL2 and usr/lib are the handheld's, whichever of the two
# below made them.
RUN set -eu; \
    if [ -n "$TOOLCHAIN_URL" ]; then \
        # The handhelds' own: the release's file, checked before it is opened
        [ -n "$TOOLCHAIN_SHA256" ] || { echo "TOOLCHAIN_URL without TOOLCHAIN_SHA256" >&2; exit 1; }; \
        curl --fail --silent --show-error --location --proto '=https' -o /tmp/toolchain.tar.xz "$TOOLCHAIN_URL"; \
        echo "$TOOLCHAIN_SHA256  /tmp/toolchain.tar.xz" | sha256sum -c -; \
        mkdir -p /opt/zyper-toolchain; \
        tar -xJf /tmp/toolchain.tar.xz -C /opt/zyper-toolchain --strip-components=1; \
        rm /tmp/toolchain.tar.xz; \
        gcc=/opt/zyper-toolchain/bin/aarch64-buildroot-linux-gnu-gcc; \
        ln -s /opt/zyper-toolchain/aarch64-buildroot-linux-gnu/sysroot /opt/zyper-sysroot; \
        echo "the handhelds' own toolchain, $TOOLCHAIN_SHA256" > /opt/zyperos/TOOLCHAIN; \
    else \
        # The stand-in: Debian's. Its arm64 libraries are in
        # /usr/lib/aarch64-linux-gnu and its SDL2 headers in /usr/include/SDL2
        gcc=/usr/bin/aarch64-linux-gnu-gcc; \
        [ -x "$gcc" ] || gcc=/usr/bin/gcc; \
        mkdir -p /opt/zyper-sysroot/usr/include; \
        ln -s /usr/include/SDL2 /opt/zyper-sysroot/usr/include/SDL2; \
        ln -s /usr/lib/aarch64-linux-gnu /opt/zyper-sysroot/usr/lib; \
        echo "a stand-in: Debian's gcc for aarch64 and Debian's SDL2" > /opt/zyperos/TOOLCHAIN; \
    fi; \
    printf '#!/bin/sh\nexec %s "$@"\n' "$gcc" > /opt/zyper-cc; \
    chmod 0755 /opt/zyper-cc; \
    test -f /opt/zyper-sysroot/usr/include/SDL2/SDL.h; \
    test -f /opt/zyper-sysroot/usr/include/SDL2/SDL_ttf.h

ENV ZYPER_CC=/opt/zyper-cc \
    ZYPER_SYSROOT=/opt/zyper-sysroot \
    ZYPER_ZYPACK_CHECK=/opt/zyperos/sdk/build/zypack-check \
    LC_ALL=C

# The image proves itself before it is anyone's: the SDK's own example,
# checked, built for the handhelds and packed, twice, to the same bytes.
# (Not --strict: the example has no pictures of its own yet.)
RUN set -eu; \
    for n in 1 2; do \
        cp -R /opt/zyperos/sdk/examples/hello-buttons /tmp/hello$n; \
        SOURCE_DATE_EPOCH=0 zyper pack /tmp/hello$n; \
        zyper check /tmp/hello$n/build/hello-buttons-*.zyper; \
    done; \
    cmp /tmp/hello1/build/hello-buttons-*.zyper /tmp/hello2/build/hello-buttons-*.zyper; \
    rm -rf /tmp/hello1 /tmp/hello2

WORKDIR /app
