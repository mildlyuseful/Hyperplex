/* Flash playlist. Duration 0 holds an entry until a short press or display timeout.
   Bitmap rows use bit 0 for the leftmost LED. Text is stored with PROGMEM. */
static const Entry playlist[] PROGMEM = {
    { .kind = ENTRY_CLOCK },
    /* { .kind = ENTRY_BITMAP, .duration_ms = 1000, .bitmap = {{1, 2, 4, 8, 16}} }, */
    /* { .kind = ENTRY_TEXT, .duration_ms = 3000, .text = my_flash_string }, */
};
