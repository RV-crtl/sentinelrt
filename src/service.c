#define _POSIX_C_SOURCE 200809L
#ifdef __QNXNTO__
#define _QNX_SOURCE
#include <sys/neutrino.h>
#include <sys/netmgr.h>
#endif
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <inttypes.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <signal.h>
#include <poll.h>
#include <sys/wait.h>
#include <sys/socket.h>
#include <time.h>

#include "service.h"
#define MAGIC SRT_MAGIC
static unsigned stall_ms=80;
static void sleep_ms(unsigned ms){struct timespec t={(time_t)(ms/1000),(long)(ms%1000)*1000000L};while(nanosleep(&t,&t)&&errno==EINTR){}}
static reply compute(request q){if(q.fault==STALL)sleep_ms(stall_ms);if(q.fault==CRASH)_exit(17);reply r={MAGIC,q.seq,q.generation,srt_application(q.role,q.seq,q.input)};if(q.fault==STALE)r.seq--;if(q.fault==RANGE)r.value=999;if(q.fault==GENERATION)r.generation--;return r;}
#ifdef __QNXNTO__
static void child_loop(int fd){int ch=ChannelCreate(0);if(ch<0){perror("ChannelCreate");_exit(20);}if(write(fd,&ch,sizeof(ch))!=(ssize_t)sizeof(ch))_exit(21);close(fd);for(;;){request q={0};int rc=MsgReceive(ch,&q,sizeof(q),NULL);if(rc<0){if(errno==EINTR)continue;_exit(22);}if(rc==0)continue;if(q.magic!=MAGIC){MsgError(rc,EINVAL);continue;}reply r=compute(q);if(MsgReply(rc,0,&r,sizeof(r))<0&&errno!=ESRCH)_exit(23);}}
#else
static void child_loop(int fd){for(;;){request q;ssize_t n=recv(fd,&q,sizeof(q),0);if(n!=(ssize_t)sizeof(q)||q.magic!=MAGIC)_exit(20);reply r=compute(q);if(send(fd,&r,sizeof(r),0)!=(ssize_t)sizeof(r))_exit(21);}}
#endif

int main(int argc,char **argv){char *end; long fd;if(argc!=3)return 2;errno=0;fd=strtol(argv[1],&end,10);if(errno||*end||fd<0||fd>1000000)return 2; if(!strcmp(argv[2],"defect")){if(setenv("SRT_DEMO_DEFECT","1",1))return 2;}else if(!strcmp(argv[2],"clean")){if(unsetenv("SRT_DEMO_DEFECT"))return 2;}else return 2;signal(SIGPIPE,SIG_IGN);child_loop((int)fd);return 2;}
