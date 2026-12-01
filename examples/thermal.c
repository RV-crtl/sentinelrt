#include "../src/service.h"
/* Example: simulated 42 C sensor and proportional cooling demand (0..100).
 * Deliberate demo defect: on sequence 4 in defect mode the controller returns
 * a value outside its contract. The SDK does not inject this fault. */
#include <stdlib.h>
int32_t srt_application(uint32_t role,uint32_t seq,int32_t input){
 if(role==0)return 42;
 if(getenv("SRT_DEMO_DEFECT") && seq==4)return 999;
 return input>=0&&input<=50?input*2:999;
}
