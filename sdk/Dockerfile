# SPDX-License-Identifier: CC0-1.0
# The SDK's image: where the catalog builds every app, and where a maker can
# build one to get the same bytes. .github/workflows/sdk-image.yml builds
# it from the lines of sdk-image.txt and prints its digest, which
# sdk-image.txt then names.
#
#     docker build -f sdk/Dockerfile \
#         --build-arg BASE=debian@sha256:<digest of a bookworm-slim> \
#         --build-arg FIRMWARE_COMMIT=<a commit of ZyperOS> \
#         --build-arg TOOLCHAIN_URL=<.../zyperos-sdk-toolchain-<version>-linux-<cpu>.tar.xz> \
#         --build-arg TOOLCHAIN_SHA256=<the line of its .sha256> \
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
#   /opt/zyperos/TOOLCHAIN  one line: which compiler this image has
#   /opt/zyper-toolchain    the handhelds' own C toolchain, as a ZyperOS
#                           release carries it
#   ZYPER_CC, ZYPER_SYSROOT, ZYPER_MKSQUASHFS, ZYPER_UNSQUASHFS
#                           that toolchain's compiler, its sysroot and its
#                           own squashfs tools, as `zyper` reads them
#   zyper                   on the PATH
#
# The toolchain is one file of a ZyperOS release (plastron's `make
# sdk-toolchain`): zyperos-sdk-toolchain-<version>-linux-<cpu>.tar.xz, with
# its SHA-256 in a .sha256 beside it. It has one folder at its top;
# relocate-sdk.sh in it is run once where it is unpacked; its compiler is
# bin/aarch64-buildroot-linux-gnu-gcc, Buildroot's wrapper, which gives the
# compiler behind it the sysroot and the flags the image was built with
# (never the .br_real beside it); its sysroot is
# aarch64-buildroot-linux-gnu/sysroot; and a pack is made with its own
# bin/mksquashfs and read with its bin/unsquashfs, since another version of
# squashfs-tools can make other bytes from the same files.
#
# Its programs run on one CPU, the <cpu> of its name: an image is built from
# it only on that CPU, and this file stops on any other.
#
# THE STAND-IN. With STAND_IN=yes and no toolchain, the image is built with
# Debian's own compiler for aarch64, Debian's SDL2 and Debian's
# squashfs-tools. It is a fallback for trying the catalog's path on a
# computer that has no toolchain file, and nothing else: its packs are not
# the bytes the handhelds' toolchain makes, the image says so in
# /opt/zyperos/TOOLCHAIN, tools/build-app marks every pack built in it, and
# tools/make-list never lists one. Without STAND_IN=yes a build with no
# toolchain stops.
ARG BASE=debian:bookworm-slim
FROM ${BASE}

ARG FIRMWARE_REPO=https://github.com/tarikbc/ZyperOS
ARG FIRMWARE_COMMIT
ARG TOOLCHAIN_URL=
ARG TOOLCHAIN_SHA256=
ARG STAND_IN=no

# The tools `zyper` asks for (a C compiler, make, pkg-config, python3), and
# SDL2, SDL2_ttf, libcurl and FFmpeg for the image's own CPU, for pictures of
# an app (libcurl for one that asks for the internet and uses it, FFmpeg's
# libavcodec and libswscale for one with video): what `zyper` names for a
# build on Debian. No pack has any of it. For the stand-in alone: Debian's
# compiler for aarch64 with arm64's SDL2, and Debian's squashfs-tools.
RUN set -eu; \
    apt-get update; \
    extra=; \
    if [ "$STAND_IN" = yes ] && [ -z "$TOOLCHAIN_URL" ]; then \
        dpkg --add-architecture arm64; \
        apt-get update; \
        extra="squashfs-tools libsdl2-dev:arm64 libsdl2-ttf-dev:arm64"; \
        [ "$(dpkg --print-architecture)" = arm64 ] || extra="$extra gcc-aarch64-linux-gnu"; \
    fi; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ca-certificates curl git make gcc libc6-dev pkg-config python3 xz-utils \
        libsdl2-dev libsdl2-ttf-dev libcurl4-openssl-dev libavcodec-dev libswscale-dev $extra; \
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
    cp src/zypack.c src/zypack.h src/cardown.h src/cardruns.h /opt/zyperos/src/; \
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
# /opt/zyper/bin/cc, mksquashfs and unsquashfs and /opt/zyper/sysroot are
# what the image's environment names, whichever of the two below made them:
# each is one line that runs the real program by its own path, which is how
# Buildroot's wrapper finds its sysroot.
RUN set -eu; \
    mkdir -p /opt/zyper/bin; \
    run() { printf '#!/bin/sh\nexec %s "$@"\n' "$2" > "/opt/zyper/bin/$1"; chmod 0755 "/opt/zyper/bin/$1"; }; \
    if [ -n "$TOOLCHAIN_URL" ]; then \
        # The handhelds' own. Its name says which CPU its programs run on.
        file=${TOOLCHAIN_URL##*/}; \
        case $file in \
        zyperos-sdk-toolchain-*-linux-"$(uname -m)".tar.xz) ;; \
        zyperos-sdk-toolchain-*-linux-*.tar.xz) echo "$file is not for this CPU ($(uname -m)): build this image on the CPU the toolchain file names" >&2; exit 1 ;; \
        *) echo "$file is no toolchain file of a ZyperOS release (zyperos-sdk-toolchain-<version>-linux-<cpu>.tar.xz)" >&2; exit 1 ;; \
        esac; \
        printf '%s' "$TOOLCHAIN_SHA256" | grep -Eq '^[0-9a-f]{64}$' || { echo "TOOLCHAIN_SHA256 is not the SHA-256 of the toolchain file (its .sha256)" >&2; exit 1; }; \
        # Checked before it is opened
        curl --fail --silent --show-error --location --proto '=https' -o "/tmp/$file" "$TOOLCHAIN_URL"; \
        echo "$TOOLCHAIN_SHA256  /tmp/$file" | sha256sum -c -; \
        # One folder at its top, and its own script run once where it stays
        mkdir /opt/zyper-toolchain; \
        tar -xJf "/tmp/$file" -C /opt/zyper-toolchain --strip-components=1; \
        rm "/tmp/$file"; \
        /opt/zyper-toolchain/relocate-sdk.sh; \
        T=/opt/zyper-toolchain; \
        test -x "$T/bin/aarch64-buildroot-linux-gnu-gcc"; \
        test -x "$T/bin/aarch64-buildroot-linux-gnu-gcc.br_real"; \
        test -x "$T/bin/mksquashfs"; \
        test -x "$T/bin/unsquashfs"; \
        run cc "$T/bin/aarch64-buildroot-linux-gnu-gcc"; \
        run mksquashfs "$T/bin/mksquashfs"; \
        run unsquashfs "$T/bin/unsquashfs"; \
        ln -s "$T/aarch64-buildroot-linux-gnu/sysroot" /opt/zyper/sysroot; \
        echo "the handhelds' own toolchain: ${file%.tar.xz}, sha256 $TOOLCHAIN_SHA256" > /opt/zyperos/TOOLCHAIN; \
    elif [ "$STAND_IN" = yes ]; then \
        # THE STAND-IN, and said to be one. Debian's arm64 libraries are in
        # /usr/lib/aarch64-linux-gnu and its SDL2 headers in /usr/include/SDL2
        gcc=/usr/bin/aarch64-linux-gnu-gcc; \
        [ -x "$gcc" ] || gcc=/usr/bin/gcc; \
        run cc "$gcc"; \
        run mksquashfs /usr/bin/mksquashfs; \
        run unsquashfs /usr/bin/unsquashfs; \
        mkdir -p /opt/zyper/sysroot/usr/include; \
        ln -s /usr/include/SDL2 /opt/zyper/sysroot/usr/include/SDL2; \
        ln -s /usr/lib/aarch64-linux-gnu /opt/zyper/sysroot/usr/lib; \
        echo "a stand-in, not the handhelds' toolchain: Debian's gcc for aarch64, Debian's SDL2 and squashfs-tools. For trying; never published" > /opt/zyperos/TOOLCHAIN; \
    else \
        echo "no toolchain: give TOOLCHAIN_URL and TOOLCHAIN_SHA256 (sdk-image.txt), or STAND_IN=yes for an image that only tries the path" >&2; \
        exit 1; \
    fi; \
    test -f /opt/zyper/sysroot/usr/include/SDL2/SDL.h; \
    test -f /opt/zyper/sysroot/usr/include/SDL2/SDL_ttf.h

ENV ZYPER_CC=/opt/zyper/bin/cc \
    ZYPER_SYSROOT=/opt/zyper/sysroot \
    ZYPER_MKSQUASHFS=/opt/zyper/bin/mksquashfs \
    ZYPER_UNSQUASHFS=/opt/zyper/bin/unsquashfs \
    ZYPER_ZYPACK_CHECK=/opt/zyperos/sdk/build/zypack-check \
    LC_ALL=C

# The image proves itself before it is anyone's: the SDK's own example, as
# the catalog holds an app (the strict check, the pack, the strict check of
# the pack), twice, to the same bytes. And the example with video built for
# this CPU, as the pictures of an app are.
RUN set -eu; \
    for n in 1 2; do \
        cp -R /opt/zyperos/sdk/examples/hello-buttons /tmp/hello$n; \
        zyper check --strict /tmp/hello$n; \
        SOURCE_DATE_EPOCH=0 zyper pack /tmp/hello$n; \
        zyper check --strict /tmp/hello$n/build/hello-buttons-*.zyper; \
    done; \
    cmp /tmp/hello1/build/hello-buttons-*.zyper /tmp/hello2/build/hello-buttons-*.zyper; \
    rm -rf /tmp/hello1 /tmp/hello2; \
    cp -R /opt/zyperos/sdk/examples/video /tmp/video; \
    ZYPER_SDK_BUILD=/tmp/sdk zyper build /tmp/video; \
    rm -rf /tmp/video /tmp/sdk

WORKDIR /app
