#ifndef SRT_SERVICE_H
#define SRT_SERVICE_H
#include <stdint.h>
#define SRT_MAGIC UINT32_C(0x534e5431)
enum fault {NORMAL,STALL,CRASH,STALE,RANGE,GENERATION};
typedef struct {uint32_t magic,seq,generation,fault,role; int32_t input;} request;
typedef struct {uint32_t magic,seq,generation; int32_t value;} reply;
/* Implement this callback in a separate translation unit. No physical output. */
int32_t srt_application(uint32_t role, uint32_t seq, int32_t input);
#endif
