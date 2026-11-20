#include "display.h"
#include <stddef.h>
#ifdef __AVR__
#include <avr/pgmspace.h>
#else
#include <string.h>
#define PROGMEM
#define pgm_read_byte(p) (*(const uint8_t *)(p))
#define pgm_read_word(p) (*(const uint16_t *)(p))
#define memcpy_P memcpy
#endif

typedef enum { ENTRY_CLOCK, ENTRY_BITMAP, ENTRY_TEXT } EntryType;
typedef struct {
    EntryType kind;
    uint16_t duration_ms;
    Frame bitmap;
    const char *text;
} Entry;
#include "playlist.h"

/* Each three-bit row is written from left to right, most significant bit first. */
static const uint8_t glyphs[][5] PROGMEM = {
    {7,5,5,5,7},{2,6,2,2,7},{7,1,7,4,7},{7,1,7,1,7},{5,5,7,1,1},
    {7,4,7,1,7},{7,4,7,5,7},{7,1,2,2,2},{7,5,7,5,7},{7,5,7,1,7},
    {2,5,7,5,5},{6,5,6,5,6},{3,4,4,4,3},{6,5,5,5,6},{7,4,6,4,7},
    {7,4,6,4,4},{3,4,5,5,3},{5,5,7,5,5},{7,2,2,2,7},{1,1,1,5,2},
    {5,5,6,5,5},{4,4,4,4,7},{5,7,7,5,5},{5,7,7,7,5},{2,5,5,5,2},
    {6,5,6,4,4},{2,5,5,7,3},{6,5,6,5,5},{3,4,2,1,6},{7,2,2,2,2},
    {5,5,5,5,7},{5,5,5,5,2},{5,5,7,7,5},{5,5,2,5,5},{5,5,2,2,2},
    {7,1,2,4,7}
};

static void draw_glyph(Frame *frame, uint8_t glyph, int16_t x) {
    for (uint8_t y = 0; y < 5; ++y) {
        uint8_t row = pgm_read_byte(&glyphs[glyph][y]);
        for (uint8_t col = 0; col < 3; ++col) {
            int16_t dest = x + col;
            if (dest >= 0 && dest < 12 && (row & (4 >> col)))
                frame->row[y] |= (uint16_t)1 << dest;
        }
    }
}

void draw_time(Frame *frame, uint8_t hours, uint8_t minutes, EditMode edit, bool blink) {
    *frame = (Frame){0};
    if (edit != SET_HOURS || !blink) {
        draw_glyph(frame, hours / 10, 0);
        draw_glyph(frame, hours % 10, 3);
    }
    if (edit != SET_MINUTES || !blink) {
        draw_glyph(frame, minutes / 10, 6);
        draw_glyph(frame, minutes % 10, 9);
    }
}

void draw_text(Frame *frame, const char *text, uint16_t scroll) {
    *frame = (Frame){0};
    for (int16_t x = -(int16_t)scroll; x < 12; x += 3) {
        char ch = pgm_read_byte(text++);
        if (!ch) break;
        if (ch >= 'a' && ch <= 'z') ch -= 'a' - 'A';
        if (ch >= 'A' && ch <= 'Z') draw_glyph(frame, 10 + ch - 'A', x);
        if (ch >= '0' && ch <= '9') draw_glyph(frame, ch - '0', x);
    }
}

uint8_t next_entry(uint8_t current) {
    return (current + 1) % (sizeof playlist / sizeof playlist[0]);
}

uint16_t entry_duration(uint8_t entry) {
    return pgm_read_word(&playlist[entry].duration_ms);
}

void draw_entry(Frame *frame, uint8_t entry, uint8_t hours, uint8_t minutes, uint16_t elapsed_ms) {
    Entry current;
    memcpy_P(&current, &playlist[entry], sizeof current);
    if (current.kind == ENTRY_BITMAP) {
        *frame = current.bitmap;
    } else if (current.kind == ENTRY_TEXT && current.text) {
        uint16_t len = 0;
        while (pgm_read_byte(current.text + len)) ++len;
        uint16_t offset = len > 4 ? (elapsed_ms / 250) % (len * 3 + 3) : 0;
        draw_text(frame, current.text, offset);
    } else {
        draw_time(frame, hours, minutes, SHOW, false);
    }
}
