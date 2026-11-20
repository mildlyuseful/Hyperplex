#include "display.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

/* Human-readable reference font for the four installed 3 x 5 digits. */
static const char *const digits[] = {
    "111101101101111", "010110010010111", "111001111100111", "111001111001111",
    "101101111001001", "111100111001111", "111100111101111", "111001010010010",
    "111101111101111", "111101111001111"
};

int main(void) {
    for (unsigned h = 0; h < 24; ++h) {
        for (unsigned m = 0; m < 60; ++m) {
            unsigned value[] = {h / 10, h % 10, m / 10, m % 10};
            Frame clock, entry, hours, minutes;
            draw_time(&clock, h, m, SHOW, false);
            draw_entry(&entry, 0, h, m, 0);
            assert(!memcmp(&clock, &entry, sizeof clock));
            draw_time(&hours, h, m, SET_HOURS, true);
            draw_time(&minutes, h, m, SET_MINUTES, true);
            for (unsigned y = 0; y < 5; ++y) {
                unsigned expected = 0;
                for (unsigned x = 0; x < 12; ++x)
                    expected |= (digits[value[x / 3]][3 * y + x % 3] == '1') << x;
                assert(clock.row[y] == expected);
                assert(hours.row[y] == (expected & 0xfc0));
                assert(minutes.row[y] == (expected & 0x03f));
            }
        }
    }
    Frame upper, lower;
    draw_text(&upper, "ERR", 0);
    draw_text(&lower, "err", 0);
    assert(upper.row[0] && !memcmp(&upper, &lower, sizeof upper));
    draw_text(&upper, "11112", 12);
    draw_time(&lower, 2, 0, SHOW, false);
    for (unsigned y = 0; y < 5; ++y)
        assert(upper.row[y] == ((lower.row[y] >> 3) & 7));
    puts("All 1440 clock frames, edit masks, default playlist and text checks passed.");
    return 0;
}
