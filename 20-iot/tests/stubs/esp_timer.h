#pragma once
#include <cstdint>
typedef struct esp_timer *esp_timer_handle_t;
struct esp_timer_create_args_t { void (*callback)(void *); void *arg; int dispatch_method; const char *name; };
int esp_timer_create(const esp_timer_create_args_t *, esp_timer_handle_t *);
int esp_timer_start_once(esp_timer_handle_t, uint64_t);
int esp_timer_stop(esp_timer_handle_t);
int64_t esp_timer_get_time();
