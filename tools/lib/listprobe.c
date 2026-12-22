/* SPDX-License-Identifier: CC0-1.0 */
/* listprobe: what a handheld makes of a signed list, said by the handheld's
 * own reader. For tools/selftest, which builds it against the ZyperOS
 * checkout's src/appcat.c and src/signed (the same files a handheld's store
 * is built from) and asks it the two things the firmware's appcat-check does
 * not print:
 *
 *     listprobe FILE KEYS LEVEL            each app the list has, "offered" or
 *                                          "stopped", then its left and stop lines
 *     listprobe FILE KEYS LEVEL keep DIR   keep the list as a card's Apps/.store
 *                                          (DIR) would: "kept", or why not
 *
 * 0 when the list verified and read (and, with keep, was kept); else 1 and
 * the reader's reason. */
#include "appcat.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv)
{
	char why[APPCAT_WHY_MAX] = "";
	char *text, *arena;
	appcat cat;
	size_t n;
	FILE *f;
	int level, i;

	if (argc != 4 && !(argc == 6 && !strcmp(argv[4], "keep"))) {
		fprintf(stderr, "usage: listprobe FILE KEYS LEVEL [keep DIR]\n");
		return 2;
	}
	level = atoi(argv[3]);
	f = fopen(argv[1], "rb");
	text = malloc(APPCAT_FILE_MAX + 1);
	arena = malloc(APPCAT_ARENA_MAX);
	if (!f || !text || !arena) {
		fprintf(stderr, "listprobe: %s cannot be read\n", argv[1]);
		return 1;
	}
	n = fread(text, 1, APPCAT_FILE_MAX + 1, f);
	fclose(f);

	if (argc == 6) {
		appcat_result r = appcat_keep(argv[5], argv[2], level, text, n, arena, APPCAT_ARENA_MAX, &cat, why, sizeof why);

		if (r != APPCAT_OK) {
			printf("not kept: %s\n", why);
			return 1;
		}
		printf("kept: seq %lld\n", cat.seq);
		return 0;
	}
	if (appcat_verify(text, n, argv[2], why, sizeof why) != APPCAT_OK ||
	    appcat_parse(text, n, level, arena, APPCAT_ARENA_MAX, &cat, why, sizeof why) != APPCAT_OK) {
		printf("refused: %s\n", why);
		return 1;
	}
	printf("seq %lld\n", cat.seq);
	for (i = 0; i < cat.napps; i++)
		printf("app %s %ld %s\n", cat.apps[i].id, cat.apps[i].build, cat.apps[i].stopped ? "stopped" : "offered");
	for (i = 0; i < cat.nleft; i++)
		printf("left %s\n", cat.left[i]);
	for (i = 0; i < cat.nstops; i++)
		printf("stop %s %ld %s\n", cat.stops[i].id, cat.stops[i].build, cat.stops[i].reason);
	return 0;
}
