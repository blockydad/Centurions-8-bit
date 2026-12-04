/* a8run: headless 800XL (atari800 as a library) driven over stdin/stdout,
   so tests can run the real cartridge frame by frame.

   Commands (one per line), replies one line each:
     run N JOY TRIG [KEY]  advance N frames holding JOY (bits: 1 up, 2 down,
                      4 left, 8 right), TRIG (1 = fire pressed) and KEY (an
                      ASCII code held down, e.g. 32 = space; 0 = none) -> "ok FRAME"
     peek ADDR LEN    hex ADDR, decimal LEN -> "hex bytes"
     pc               the 6502's program counter (debugging) -> "hex"
     poke ADDR HEX    write the bytes HEX (pairs of hex digits) to RAM from hex
                      ADDR (tools: e.g. a sound to audition) -> "ok"
     shot FILE        write the screen as a binary PPM (384x240) -> "ok"
     pokey ADDR VAL   write a POKEY register (hex), as a stray program would
                      (tests: a sound setting left behind) -> "ok"
     rec FILE         from now on, append each frame's sound to FILE (raw
                      PCM; "rec -" stops) -> "ok RATE CHANNELS BYTES-PER-SAMPLE"
     quit
   Usage: a8run <cart.rom|cart.car> <cart-type, 0 for .car>                                        */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "libatari800.h"
void POKEY_PutByte(unsigned short addr, unsigned char byte);   /* (pokey.h) */
extern unsigned short CPU_regPC;                                  /* (cpu.h) */

extern int Colours_table[256];

int main(int argc, char **argv)
{
	setvbuf(stdout, NULL, _IOLBF, 0);       /* replies must not sit in a pipe buffer */
	if (argc < 3) { fprintf(stderr, "usage: a8run cart type\n"); return 2; }
	/* cart-type 0: the image is a .car file that carries its own type */
	char *args[] = { "a8run", "-xl", "-xl-rev", "altirra", "-nobasic", "-ntsc",
	                 "-cart", argv[1], "-cart-type", argv[2], NULL };
	int n = strcmp(argv[2], "0") ? 10 : 8;
	if (!libatari800_init(n, args)) { fprintf(stderr, "init failed\n"); return 1; }
	input_template_t in;
	libatari800_clear_input_array(&in);
	char line[512];
	FILE *rec = NULL;
	while (fgets(line, sizeof line, stdin)) {
		char cmd[16] = "", arg[400] = "";
		unsigned a = 0, b = 0, c = 0, d = 0;
		sscanf(line, "%15s", cmd);
		if (!strcmp(cmd, "run")) {
			sscanf(line, "%*s %u %u %u %u", &a, &b, &c, &d);
			in.joy0 = (unsigned char)b; in.trig0 = (unsigned char)c;
			in.keychar = (unsigned char)d;
			for (unsigned i = 0; i < a; i++) {
				libatari800_next_frame(&in);
				if (rec)
					fwrite(libatari800_get_sound_buffer(), 1,
					       libatari800_get_sound_buffer_len(), rec);
			}
			printf("ok %d\n", libatari800_get_frame_number());
		} else if (!strcmp(cmd, "pokey")) {
			sscanf(line, "%*s %x %x", &a, &b);
			POKEY_PutByte((unsigned short) a, (unsigned char) b);
			printf("ok\n");
		} else if (!strcmp(cmd, "peek")) {
			sscanf(line, "%*s %x %u", &a, &b);
			unsigned char *m = libatari800_get_main_memory_ptr();
			for (unsigned i = 0; i < b; i++) printf("%02x", m[(a + i) & 0xffff]);
			printf("\n");
		} else if (!strcmp(cmd, "pc")) {
			printf("%04x\n", CPU_regPC);
		} else if (!strcmp(cmd, "poke")) {
			static char hex[4096];
			sscanf(line, "%*s %x %4095s", &a, hex);
			unsigned char *m = libatari800_get_main_memory_ptr();
			for (unsigned i = 0; hex[2 * i] && hex[2 * i + 1]; i++) {
				unsigned v;
				sscanf(hex + 2 * i, "%2x", &v);
				m[(a + i) & 0xffff] = v;
			}
			printf("ok\n");
		} else if (!strcmp(cmd, "shot")) {
			sscanf(line, "%*s %399s", arg);
			unsigned char *s = libatari800_get_screen_ptr();
			FILE *f = fopen(arg, "wb");
			fprintf(f, "P6\n384 240\n255\n");
			for (int i = 0; i < 384 * 240; i++) {
				int rgb = Colours_table[s[i]];
				fputc((rgb >> 16) & 255, f); fputc((rgb >> 8) & 255, f); fputc(rgb & 255, f);
			}
			fclose(f);
			printf("ok\n");
		} else if (!strcmp(cmd, "rec")) {
			sscanf(line, "%*s %399s", arg);
			if (rec) fclose(rec);
			rec = strcmp(arg, "-") ? fopen(arg, "wb") : NULL;
			printf("ok %d %d %d\n", libatari800_get_sound_frequency(),
			       libatari800_get_num_sound_channels(), libatari800_get_sound_sample_size());
		} else if (!strcmp(cmd, "quit")) {
			break;
		} else {
			printf("error unknown command\n");
		}
		fflush(stdout);
	}
	if (rec) fclose(rec);
	libatari800_exit();
	return 0;
}
