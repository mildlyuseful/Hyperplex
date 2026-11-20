#pragma once
#include <stdint.h>
#include <stdbool.h>

typedef struct { uint16_t row[5]; } Frame;  /* Bit zero is the leftmost LED. */
typedef enum { SHOW, SET_HOURS, SET_MINUTES } EditMode;

void draw_time(Frame *frame, uint8_t hours, uint8_t minutes, EditMode edit, bool blink);
void draw_text(Frame *frame, const char *text, uint16_t scroll);
void draw_entry(Frame *frame, uint8_t entry, uint8_t hours, uint8_t minutes, uint16_t elapsed_ms);
uint8_t next_entry(uint8_t current);
uint16_t entry_duration(uint8_t entry);
