#include <stdint.h>
#include <stdio.h>

uint32_t transform(uint32_t value) {
    return value * 3u + 7u;
}

int main(void) {
    const uint32_t inputs[] = {0u, 1u, 42u, UINT32_MAX};
    for (unsigned i = 0; i < sizeof inputs / sizeof inputs[0]; i++) {
        printf("%u -> %u\n", inputs[i], transform(inputs[i]));
    }
    return 0;
}
