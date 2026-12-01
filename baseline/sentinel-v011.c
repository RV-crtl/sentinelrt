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

/* Demonstration supervisor: only simulated command permission, no physical outputs. */
enum fault {NORMAL,STALL,CRASH,STALE,RANGE,GENERATION};
enum result {OK,TIMEOUT,IPC_ERROR,BAD_SEQ,BAD_RANGE,BAD_GENERATION};
static const char *fault_names[]={"normal","stall","crash","stale","range","generation"};
static const char *result_names[]={"ok","timeout","ipc_error","bad_seq","bad_range","bad_generation"};
#ifdef __QNXNTO__
static const char *backend="qnx-msgsend";
#else
static const char *backend="posix-socketpair";
#endif
#define DEADLINE_MS 40
#define RESTART_LIMIT 2
#define HEALTHY_REQUIRED 3
#define N_STEPS 12
#define MAGIC UINT32_C(0x534e5431)
typedef struct {uint32_t magic,seq,generation,fault;} request;
typedef struct {uint32_t magic,seq,generation; int32_t value;} reply;
typedef struct {pid_t pid;int fd;} worker;
static uint64_t now_us(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)){perror("clock_gettime");exit(2);}return (uint64_t)t.tv_sec*1000000u+(uint64_t)t.tv_nsec/1000u;}
static void sleep_ms(unsigned ms){struct timespec t={(time_t)(ms/1000),(long)(ms%1000)*1000000L};while(nanosleep(&t,&t)&&errno==EINTR){}}
static int ready(int fd, unsigned ms){uint64_t deadline=now_us()+ms*1000u;struct pollfd p={fd,POLLIN,0};for(;;){uint64_t t=now_us();if(t>=deadline)return 0;int rc=poll(&p,1,(int)((deadline-t+999)/1000));if(rc>=0)return rc;if(errno!=EINTR)return -1;}}
static reply compute(request q){if(q.fault==STALL)sleep_ms(160);if(q.fault==CRASH)_exit(17);reply r={MAGIC,q.seq,q.generation,42};if(q.fault==STALE)r.seq--;if(q.fault==RANGE)r.value=999;if(q.fault==GENERATION)r.generation--;return r;}
#ifdef __QNXNTO__
static void child_loop(int fd){int ch=ChannelCreate(0);if(ch<0){perror("ChannelCreate");_exit(20);}if(write(fd,&ch,sizeof(ch))!=(ssize_t)sizeof(ch))_exit(21);close(fd);for(;;){request q={0};int rc=MsgReceive(ch,&q,sizeof(q),NULL);if(rc<0){if(errno==EINTR)continue;_exit(22);}if(rc==0)continue;if(q.magic!=MAGIC){MsgError(rc,EINVAL);continue;}reply r=compute(q);if(MsgReply(rc,0,&r,sizeof(r))<0&&errno!=ESRCH)_exit(23);}}
#else
static void child_loop(int fd){for(;;){request q;ssize_t n=recv(fd,&q,sizeof(q),0);if(n!=(ssize_t)sizeof(q)||q.magic!=MAGIC)_exit(20);reply r=compute(q);if(send(fd,&r,sizeof(r),0)!=(ssize_t)sizeof(r))_exit(21);}}
#endif
static int stop(worker *w){if(w->fd>=0){
#ifdef __QNXNTO__
ConnectDetach(w->fd);
#else
close(w->fd);
#endif
w->fd=-1;}if(w->pid<=0)return 0;pid_t pid=w->pid;int status;pid_t got=waitpid(pid,&status,WNOHANG);if(got==pid||(got<0&&errno==ECHILD)){w->pid=-1;return 0;}if(kill(pid,SIGKILL)<0&&errno!=ESRCH)return -1;uint64_t until=now_us()+500000;do{got=waitpid(pid,&status,WNOHANG);if(got==pid||(got<0&&errno==ECHILD)){w->pid=-1;return 0;}if(got<0&&errno!=EINTR)return -1;sleep_ms(1);}while(now_us()<until);return -1;}
static int start(worker *w){int f[2];
#ifdef __QNXNTO__
if(pipe(f))return -1;
#else
if(socketpair(AF_UNIX,SOCK_SEQPACKET,0,f))return -1;
#endif
pid_t pid=fork();if(pid<0){close(f[0]);close(f[1]);return -1;}if(!pid){close(f[0]);child_loop(f[1]);_exit(24);}close(f[1]);w->pid=pid;
#ifdef __QNXNTO__
int ch=-1;if(ready(f[0],500)<=0||read(f[0],&ch,sizeof(ch))!=(ssize_t)sizeof(ch)){close(f[0]);stop(w);return -1;}close(f[0]);w->fd=ConnectAttach(ND_LOCAL_NODE,pid,ch,_NTO_SIDE_CHANNEL,0);if(w->fd<0){perror("ConnectAttach");stop(w);return -1;}
#else
w->fd=f[0];
#endif
return 0;}
static enum result exchange(worker *w,request q,uint64_t *elapsed){reply r={0};uint64_t t=now_us();enum result status=OK;
#ifdef __QNXNTO__
uint64_t timeout=(uint64_t)DEADLINE_MS*1000000u;
if(TimerTimeout(CLOCK_MONOTONIC,_NTO_TIMEOUT_SEND|_NTO_TIMEOUT_REPLY,NULL,&timeout,NULL)<0)status=IPC_ERROR;
else if(MsgSend(w->fd,&q,sizeof(q),&r,sizeof(r))<0)status=errno==ETIMEDOUT?TIMEOUT:IPC_ERROR;
#else
if(send(w->fd,&q,sizeof(q),0)!=(ssize_t)sizeof(q))status=IPC_ERROR;
else{int rc=ready(w->fd,DEADLINE_MS);if(rc==0)status=TIMEOUT;else if(rc<0||recv(w->fd,&r,sizeof(r),0)!=(ssize_t)sizeof(r))status=IPC_ERROR;}
#endif
*elapsed=now_us()-t;if(status==OK&&*elapsed>DEADLINE_MS*1000u)status=TIMEOUT;
if(status!=OK)return status;
if(r.magic!=MAGIC||r.seq!=q.seq)return BAD_SEQ;
if(r.generation!=q.generation)return BAD_GENERATION;
if(r.value<0||r.value>100)return BAD_RANGE;
return OK;}
static enum fault injected(int scenario,int step){if(scenario==0)return NORMAL;if(scenario==6)return(step==4||step==6||step==8)?STALL:NORMAL;return step==4?(enum fault)scenario:NORMAL;}
static int run(int scenario,int trial){worker w={-1,-1};if(start(&w)){fprintf(stderr,"worker startup failed (scenario %d trial %d)\n",scenario,trial);return 2;}unsigned gen=1,streak=0,restarts=0;int enabled=0,locked=0;const char *name=scenario==6?"restart_storm":fault_names[scenario];for(int step=0;step<N_STEPS;step++){
 enum fault f=injected(scenario,step);int arm=(step==3||step==5||step==8||step==11);int restarted=0;uint64_t elapsed=0;enum result res=IPC_ERROR;
 if(!locked){request q={MAGIC,(uint32_t)(step+1),gen,(uint32_t)f};res=exchange(&w,q,&elapsed);}
 if(!locked&&res==OK){if(streak<HEALTHY_REQUIRED)streak++;if(arm&&streak>=HEALTHY_REQUIRED)enabled=1;}
 else{enabled=0;streak=0;if(!locked){if(stop(&w)){fprintf(stderr,"worker stop failed (scenario %d trial %d)\n",scenario,trial);return 2;}if(restarts<RESTART_LIMIT){if(start(&w)){fprintf(stderr,"worker startup failed (scenario %d trial %d)\n",scenario,trial);return 2;}restarts++;gen++;restarted=1;}else locked=1;}}
 printf("{\"backend\":\"%s\",\"scenario\":\"%s\",\"trial\":%d,\"step\":%d,\"injected\":\"%s\",\"result\":\"%s\",\"latency_us\":%"PRIu64",\"deadline_us\":%d,\"arm_request\":%d,\"healthy_streak\":%u,\"enabled\":%d,\"generation\":%u,\"restarted\":%d,\"restarts\":%u,\"locked\":%d}\n",backend,name,trial,step,fault_names[f],locked&&!elapsed?"locked":result_names[res],elapsed,DEADLINE_MS*1000,arm,streak,enabled,gen,restarted,restarts,locked);
 fflush(stdout);
 }return stop(&w)?2:0;}
int main(int argc,char **argv){int trials=1;if(argc==3&&strcmp(argv[1],"--trials")==0){char *end;long n=strtol(argv[2],&end,10);if(*end||n<1||n>100)return 2;trials=(int)n;}else if(argc!=1){fprintf(stderr,"Usage: %s [--trials 1..100]\n",argv[0]);return 2;}signal(SIGPIPE,SIG_IGN);for(int t=0;t<trials;t++)for(int s=0;s<7;s++)if(run(s,t))return 2;return 0;}
