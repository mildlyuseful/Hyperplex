#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/pgmspace.h>
#include <avr/sleep.h>
#include <util/atomic.h>
#include <util/delay.h>
#include "display.h"
#include "addresses.h"

enum { LED = PIN0_bm, POWER_N = PIN1_bm, BUTTON = PIN2_bm };
enum { ADDRESS_PINS = 0x7e };  /* PA1..PA6; PA0 remains UPDI. */
enum { ACTIVE_MS = 10000, LONG_MS = 2000, DEBOUNCE_MS = 25, DUTY = 76 };
/* ADC counts (VDD / 1024). Pre-charge aims this far below the measured floating level and
   stops within STOP_COUNTS of the aim; levels outside the sane range use the group mean. */
enum { MARGIN_COUNTS = 20, STOP_COUNTS = 4, LEVEL_MIN = 200, LEVEL_MAX = 950 };
#define DAY_SECONDS 86400UL
#define PULL_ON  (PORT_PULLUPEN_bm | PORT_ISC_INPUT_DISABLE_gc)
#define PULL_OFF PORT_ISC_INPUT_DISABLE_gc

static volatile uint16_t ticks;
static volatile uint32_t seconds_at_zero;
static Frame latched;
/* Where the three floating crossplex nodes settle during each pixel's set [0] and clear [1]. */
static uint16_t level[60][2];
static const char fault_message[] PROGMEM = "ERR";

ISR(TCB0_INT_vect) {
    TCB0.INTFLAGS = TCB_CAPT_bm;
    ++ticks;
}
ISR(PORTC_PORT_vect) {
    PORTC.INTFLAGS = BUTTON;
}
ISR(RTC_CNT_vect) {
    RTC.INTFLAGS = RTC_OVF_bm;
    seconds_at_zero = (seconds_at_zero + 65536UL) % DAY_SECONDS;
}

static uint16_t millis(void) {
    uint16_t value;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { value = ticks; }
    return value;
}

static uint32_t day_time(void) {
    uint32_t base;
    uint16_t count;
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
        base = seconds_at_zero;
        count = RTC.CNT;
        if (RTC.INTFLAGS & RTC_OVF_bm) {
            count = RTC.CNT;
            base += 65536UL;
        }
    }
    return (base + count) % DAY_SECONDS;
}

static void set_time(uint8_t hours, uint8_t minutes) {
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
        /* Shift the epoch against the running counter. No synchronized counter
           write or lost overflow at the end of an editing session. */
        uint32_t now = day_time();
        uint32_t desired = hours * 3600UL + minutes * 60UL;
        seconds_at_zero = (seconds_at_zero + DAY_SECONDS + desired - now) % DAY_SECONDS;
    }
}

static bool start_crystal(void) {
    _PROTECTED_WRITE(CLKCTRL.XOSC32KCTRLA,
                     CLKCTRL_CSUT_32K_gc | CLKCTRL_RUNSTDBY_bm | CLKCTRL_ENABLE_bm);
    RTC.CLKSEL = RTC_CLKSEL_TOSC32K_gc;
    RTC.CTRLA = RTC_RUNSTDBY_bm | RTC_PRESCALER_DIV32768_gc | RTC_RTCEN_bm;
    uint16_t start = millis();
    while (!(CLKCTRL.MCLKSTATUS & CLKCTRL_XOSC32KS_bm) || RTC.STATUS) {
        if ((uint16_t)(millis() - start) >= 6000) return false;
    }
    RTC.PER = UINT16_MAX;
    /* Confirm a real one-second count before displaying time. */
    uint16_t first = RTC.CNT;
    start = millis();
    while (RTC.CNT == first) {
        if ((uint16_t)(millis() - start) >= 1800) return false;
    }
    RTC.INTFLAGS = RTC_OVF_bm;
    RTC.INTCTRL = RTC_OVF_bm;
    return true;
}

/* Crossplex writes.
 *
 * A command drives three pins and leaves three floating. Each floating node settles between
 * the driven levels (about 1.4 V for a set, 2.2 V for a clear on the first board). If it starts
 * from 0 V it charges through other detectors and their pulses write other latches, so every
 * command first raises all six nodes together, with short pull-up pulses under ADC control, to
 * just below that level. Bulk writes drive all six pins and are used to clear the display.
 * Pins change together only through single VPORTA stores, and the lines are released before
 * they are pulled low so no floating node is ever left far above a driven one. */
static void lines_low(void) {
    VPORTA.OUT = 0;
    VPORTA.DIR = ADDRESS_PINS;
    _delay_us(20);
}

static void release_then_low(void) {
    VPORTA.DIR = 0;
    _delay_us(10);
    lines_low();
}

static uint16_t adc_read(uint8_t pin) {
    ADC0.MUXPOS = pin;
    ADC0.COMMAND = ADC_STCONV_bm;
    while (!(ADC0.INTFLAGS & ADC_RESRDY_bm)) {}
    return ADC0.RES;
}

static void bulk(uint8_t high) {
    lines_low();
    VPORTA.OUT = high;
    _delay_us(100);
    VPORTA.OUT = 0;
    _delay_us(30);
}

/* Old-style write from all-low: it disturbs other latches, so only with the LEDs off. */
static uint16_t settle_level(uint8_t high, uint8_t low) {
    lines_low();
    VPORTA.DIR = 0;
    _delay_us(2);
    VPORTA.OUT = high;
    VPORTA.DIR = high | low;
    _delay_us(200);
    uint16_t sum = 0;
    uint8_t count = 0;
    for (uint8_t pin = 1; pin <= 6; ++pin) {
        if ((high | low) & (1 << pin)) continue;
        adc_read(pin);
        sum += adc_read(pin);
        ++count;
    }
    release_then_low();
    return sum / count;
}

static void calibrate(void) {
    uint32_t total[2] = {0, 0};
    uint8_t good[2] = {0, 0};
    for (uint8_t pixel = 0; pixel < 60; ++pixel) {
        uint8_t single = pgm_read_byte(&addresses[pixel][0]);
        uint8_t pair = pgm_read_byte(&addresses[pixel][1]);
        level[pixel][0] = settle_level(single, pair);
        level[pixel][1] = settle_level(pair, single);
        for (uint8_t kind = 0; kind < 2; ++kind) {
            uint16_t v = level[pixel][kind];
            if (v >= LEVEL_MIN && v <= LEVEL_MAX) { total[kind] += v; ++good[kind]; }
        }
    }
    for (uint8_t kind = 0; kind < 2; ++kind) {
        uint16_t mean = good[kind] ? total[kind] / good[kind] : 0;
        for (uint8_t pixel = 0; pixel < 60; ++pixel) {
            uint16_t v = level[pixel][kind];
            if (v < LEVEL_MIN || v > LEVEL_MAX) level[pixel][kind] = mean;
        }
    }
}

static void clear_all(void) {
    for (uint8_t i = 0; i < sizeof bulk_clear; ++i) bulk(pgm_read_byte(&bulk_clear[i]));
}

static inline void pullup_pulse(uint8_t pin) {
    volatile uint8_t *ctrl = &PORTA.PIN0CTRL + pin;
    /* Two consecutive single-cycle stores: the pull-up is on for one 100 ns cycle. */
    __asm__ __volatile__("st %a0, %1\n\tst %a0, %2"
                         :: "z"(ctrl), "r"((uint8_t)PULL_ON), "r"((uint8_t)PULL_OFF) : "memory");
}

/* From all-low, raise the six floating nodes together to target. Pulses are interleaved so no
   node gets more than one pulse ahead of another. */
static void precharge(uint16_t target) {
    lines_low();
    VPORTA.DIR = 0;
    for (uint8_t round = 0; round < 250; ++round) {
        uint8_t pulses[7] = {0};
        bool any = false;
        for (uint8_t pin = 1; pin <= 6; ++pin) {
            uint16_t v = adc_read(pin);
            if (v + STOP_COUNTS < target) {
                uint16_t gap = target - v;
                pulses[pin] = gap > 300 ? 4 : gap > 120 ? 2 : 1;
                any = true;
            }
        }
        if (!any) return;
        /* An interrupt between a pulse's two stores would hold that pull-up on for the whole
           handler, lifting one node volts above the rest. The burst lasts about 12 us. */
        ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
            for (uint8_t k = 0; k < 4; ++k)
                for (uint8_t pin = 1; pin <= 6; ++pin)
                    if (pulses[pin] > k) pullup_pulse(pin);
        }
    }
}

static void command_pixel(uint8_t pixel, bool on) {
    uint8_t single = pgm_read_byte(&addresses[pixel][0]);
    uint8_t pair = pgm_read_byte(&addresses[pixel][1]);
    uint16_t floating = level[pixel][on ? 0 : 1];
    precharge(floating > MARGIN_COUNTS ? floating - MARGIN_COUNTS : 0);
    VPORTA.OUT = on ? single : pair;  /* no effect yet: all six are inputs */
    VPORTA.DIR = single | pair;       /* one store */
    _delay_us(100);
    release_then_low();
}

static void write_frame(const Frame *next, bool force) {
    for (uint8_t y = 0; y < 5; ++y) {
        uint16_t changed = force ? 0x0fff : (latched.row[y] ^ next->row[y]);
        for (uint8_t x = 0; x < 12; ++x) {
            uint16_t bit = (uint16_t)1 << x;
            if (changed & bit) command_pixel(y * 12 + x, next->row[y] & bit);
        }
    }
    latched = *next;
}

static void fade(bool up) {
    for (uint8_t i = 0; i <= DUTY; i += 4) {
        TCA0.SINGLE.CMP0BUF = up ? i : DUTY - i;
        _delay_ms(1);
    }
}

static void power_on(void) {
    VPORTA.OUT = 0;
    VPORTA.DIR = ADDRESS_PINS;
    PORTB.OUTCLR = LED | POWER_N;
    _delay_ms(100);  /* 100 kOhm and 100 nF on the high-side FET gate. */
    ADC0.CTRLC = ADC_SAMPCAP_bm | ADC_REFSEL_VDDREF_gc | ADC_PRESC_DIV8_gc;
    ADC0.CTRLA = ADC_ENABLE_bm;
    calibrate();     /* LEDs are still off */
    clear_all();
    latched = (Frame){0};
}

static void lights_on(void) {
    TCA0.SINGLE.PER = 255;
    TCA0.SINGLE.CMP0 = 0;
    TCA0.SINGLE.CTRLB = TCA_SINGLE_CMP0EN_bm | TCA_SINGLE_WGMODE_SINGLESLOPE_gc;
    TCA0.SINGLE.CTRLA = TCA_SINGLE_CLKSEL_DIV16_gc | TCA_SINGLE_ENABLE_bm;
    fade(true);
}

static void power_off(void) {
    fade(false);
    TCA0.SINGLE.CTRLB = 0;
    TCA0.SINGLE.CTRLA = 0;
    PORTB.OUTCLR = LED;
    VPORTA.DIR = 0;
    VPORTA.OUT = 0;
    ADC0.CTRLA = 0;
    PORTB.OUTSET = POWER_N;
}

static bool pressed(void) { return !(VPORTC.IN & BUTTON); }

static void standby(void) {
    set_sleep_mode(SLEEP_MODE_STANDBY);
    /* Recheck the pin with interrupts masked so an edge at sleep entry is kept. */
    for (;;) {
        cli();
        if (pressed()) { sei(); return; }
        sleep_enable();
        sei();
        sleep_cpu();
        sleep_disable();
    }
}

static void init_io(void) {
    VPORTA.DIR = 0;
    VPORTA.OUT = 0;
    PORTA.PIN1CTRL = PORTA.PIN2CTRL = PORTA.PIN3CTRL = PORT_ISC_INPUT_DISABLE_gc;
    PORTA.PIN4CTRL = PORTA.PIN5CTRL = PORTA.PIN6CTRL = PORT_ISC_INPUT_DISABLE_gc;
    PORTB.OUTSET = POWER_N;
    PORTB.OUTCLR = LED;
    PORTB.DIRSET = LED | POWER_N;
    PORTC.PIN2CTRL = PORT_PULLUPEN_bm | PORT_ISC_BOTHEDGES_gc;
    PORTC.INTFLAGS = BUTTON;
    TCB0.CTRLB = TCB_CNTMODE_INT_gc;
    TCB0.CCMP = (F_CPU + 500) / 1000 - 1;
    TCB0.INTCTRL = TCB_CAPT_bm;
    TCB0.CTRLA = TCB_CLKSEL_CLKDIV1_gc | TCB_ENABLE_bm;
}

static void pixel_test(void) {
    Frame frame = {0};
    lights_on();
    for (uint8_t pixel = 0; pixel < 60; ++pixel) {
        frame = (Frame){0};
        frame.row[pixel / 12] = (uint16_t)1 << (pixel % 12);
        write_frame(&frame, false);
        _delay_ms(140);
    }
    for (uint8_t y = 0; y < 5; ++y) frame.row[y] = 0x0fff;
    write_frame(&frame, false);
    _delay_ms(900);
    power_off();
    while (pressed()) _delay_ms(10);
}

static void show_session(bool woke_by_button) {
    uint8_t entry = 0, hours = 0, minutes = 0;
    EditMode edit = SHOW;
    bool raw = pressed(), stable = raw, long_consumed = false;
    bool skip_release = woke_by_button && raw;
    uint16_t now = millis(), edge = now, down = now, activity = now, entry_start = now;
    uint16_t last_render = now - 32;
    bool first = true;
    power_on();

    for (;;) {
        now = millis();
        bool sample = pressed();
        if (sample != raw) { raw = sample; edge = now; }
        if (raw != stable && (uint16_t)(now - edge) >= DEBOUNCE_MS) {
            stable = raw;
            activity = now;
            if (stable) {
                down = now;
                long_consumed = false;
            } else {
                if (!long_consumed && !skip_release) {
                    if (edit == SET_HOURS) hours = (hours + 1) % 24;
                    else if (edit == SET_MINUTES) minutes = (minutes + 1) % 60;
                    else { entry = next_entry(entry); entry_start = now; }
                }
                skip_release = false;
            }
        }
        if (stable && !long_consumed && (uint16_t)(now - down) >= LONG_MS) {
            long_consumed = true;
            activity = now;
            if (edit == SHOW) {
                uint32_t seconds = day_time();
                hours = seconds / 3600;
                minutes = (seconds / 60) % 60;
                edit = SET_HOURS;
            } else if (edit == SET_HOURS) {
                edit = SET_MINUTES;
            } else {
                set_time(hours, minutes);
                edit = SHOW;
                entry = 0;
                entry_start = now;
            }
        }
        if (edit == SHOW && !stable && (uint16_t)(now - activity) >= ACTIVE_MS) break;
        uint16_t duration = entry_duration(entry);
        if (edit == SHOW && duration && (uint16_t)(now - entry_start) >= duration) {
            entry = next_entry(entry);
            entry_start = now;
        }
        if ((uint16_t)(now - last_render) >= 32) {
            Frame frame;
            if (edit == SHOW) {
                uint32_t seconds = day_time();
                draw_entry(&frame, entry, seconds / 3600, (seconds / 60) % 60, now - entry_start);
            } else {
                draw_time(&frame, hours, minutes, edit, (now / 400) & 1);
            }
            write_frame(&frame, false);
            if (first) { lights_on(); first = false; }
            last_render = now;
        }
        set_sleep_mode(SLEEP_MODE_IDLE);
        sleep_mode();
    }
    power_off();
}

int main(void) {
    /* 10 MHz: the 100 ns pull-up pulses set the pre-charge resolution. */
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB, CLKCTRL_PDIV_2X_gc | CLKCTRL_PEN_bm);
    init_io();
    sei();
    _delay_ms(DEBOUNCE_MS);
    bool diagnostic = pressed();
    if (!start_crystal()) {
        power_on();
        Frame fault;
        draw_text(&fault, fault_message, 0);
        write_frame(&fault, false);
        lights_on();
        for (;;) sleep_mode();
    }
    if (diagnostic) { power_on(); pixel_test(); }
    show_session(false);
    for (;;) {
        standby();
        show_session(true);
    }
}
