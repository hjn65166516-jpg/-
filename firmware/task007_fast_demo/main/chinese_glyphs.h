#pragma once

#include <stddef.h>
#include <stdint.h>

#define WQ_CHINESE_GLYPH_SIZE 18

/* Returns 18 rows x 3 bytes, MSB first, or NULL for an unknown codepoint. */
const uint8_t *wq_chinese_glyph_rows(uint32_t codepoint);

