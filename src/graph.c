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
static unsigned stall_ms=80;
#define MAGIC UINT32_C(0x534e5431)
typedef struct {uint32_t magic,seq,generation,fault,role; int32_t input;} request;
typedef struct {uint32_t magic,seq,generation; int32_t value;} reply;
typedef struct {pid_t pid;int fd;} worker;
static uint64_t now_us(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)){perror("clock_gettime");exit(2);}return (uint64_t)t.tv_sec*1000000u+(uint64_t)t.tv_nsec/1000u;}
static void sleep_ms(unsigned ms){struct timespec t={(time_t)(ms/1000),(long)(ms%1000)*1000000L};while(nanosleep(&t,&t)&&errno==EINTR){}}
static int ready(int fd, unsigned ms){uint64_t deadline=now_us()+ms*1000u;struct pollfd p={fd,POLLIN,0};for(;;){uint64_t t=now_us();if(t>=deadline)return 0;int rc=poll(&p,1,(int)((deadline-t+999)/1000));if(rc>=0)return rc;if(errno!=EINTR)return -1;}}
static reply compute(request q){if(q.fault==STALL)sleep_ms(stall_ms);if(q.fault==CRASH)_exit(17);reply r={MAGIC,q.seq,q.generation,q.role==0?42:(q.input>=0&&q.input<=50?q.input*2:999)};if(q.fault==STALE)r.seq--;if(q.fault==RANGE)r.value=999;if(q.fault==GENERATION)r.generation--;return r;}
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
static int start(worker *w,int other_fd){int f[2];
#ifdef __QNXNTO__
if(pipe(f))return -1;
#else
if(socketpair(AF_UNIX,SOCK_SEQPACKET,0,f))return -1;
#endif
pid_t pid=fork();if(pid<0){close(f[0]);close(f[1]);return -1;}if(!pid){close(f[0]);
#ifndef __QNXNTO__
if(other_fd>=0)close(other_fd);
#else
(void)other_fd;
#endif
child_loop(f[1]);_exit(24);}close(f[1]);w->pid=pid;
#ifdef __QNXNTO__
int ch=-1;if(ready(f[0],500)<=0||read(f[0],&ch,sizeof(ch))!=(ssize_t)sizeof(ch)){close(f[0]);stop(w);return -1;}close(f[0]);w->fd=ConnectAttach(ND_LOCAL_NODE,pid,ch,_NTO_SIDE_CHANNEL,0);if(w->fd<0){perror("ConnectAttach");stop(w);return -1;}
#else
w->fd=f[0];
#endif
return 0;}
static enum result exchange(worker *w,request q,uint64_t *elapsed,unsigned deadline_ms,int32_t *value){reply r={0};uint64_t t=now_us();enum result status=OK;
#ifdef __QNXNTO__
uint64_t timeout=(uint64_t)deadline_ms*1000000u;
if(TimerTimeout(CLOCK_MONOTONIC,_NTO_TIMEOUT_SEND|_NTO_TIMEOUT_REPLY,NULL,&timeout,NULL)<0)status=IPC_ERROR;
else if(MsgSend(w->fd,&q,sizeof(q),&r,sizeof(r))<0)status=errno==ETIMEDOUT?TIMEOUT:IPC_ERROR;
#else
if(send(w->fd,&q,sizeof(q),0)!=(ssize_t)sizeof(q))status=IPC_ERROR;
else{int rc=ready(w->fd,deadline_ms);if(rc==0)status=TIMEOUT;else if(rc<0||recv(w->fd,&r,sizeof(r),0)!=(ssize_t)sizeof(r))status=IPC_ERROR;}
#endif
*elapsed=now_us()-t;if(status==OK&&*elapsed>deadline_ms*1000u)status=TIMEOUT;
if(status!=OK)return status;
if(r.magic!=MAGIC||r.seq!=q.seq)return BAD_SEQ;
if(r.generation!=q.generation)return BAD_GENERATION;
if(r.value<0||r.value>100)return BAD_RANGE;
*value=r.value;return OK;}


/* Two real worker processes; the controller consumes the verified sensor value.
 * Global permission is only a simulated bit. No external service or actuator. */
typedef struct {enum fault sf,cf; unsigned arm;} tick;
#define T(s,c,a) {s,c,a}
static const tick normal[]={T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,0)};
static const tick sensor_stall[]={T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,1),T(STALL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,0)};
static const tick sensor_crash[]={T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,1),T(CRASH,NORMAL,0),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,0)};
static const tick controller_range[]={T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,1),T(NORMAL,RANGE,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,0)};
static const tick mixed[]={T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,1),T(STALE,GENERATION,1),T(NORMAL,GENERATION,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1)};
static const tick lockout[]={T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,1),T(NORMAL,CRASH,1),T(NORMAL,RANGE,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1)};
static const tick boundary[]={T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,0),T(NORMAL,NORMAL,1),T(STALL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,1),T(NORMAL,NORMAL,0)};
static const char *names[]={"normal","sensor_stall","sensor_crash","controller_range","mixed","lockout"};
static const tick *cases[]={normal,sensor_stall,sensor_crash,controller_range,mixed,lockout};
static int graph_run(const char *suite,const char *name,const tick *steps,unsigned trial,unsigned deadline,unsigned delay){
 worker w[2]={{-1,-1},{-1,-1}}; unsigned gen[2]={1,1}, rest[2]={0,0},streak=0;int enabled=0,locked=0,rc=2;stall_ms=delay;
 uint64_t origin=now_us();if(start(&w[0],-1)||start(&w[1],w[0].fd))goto cleanup;
 for(unsigned i=0;i<8;i++){
  tick a=steps[i];uint64_t begin=now_us()-origin, sl=0,cl=0;int32_t sv=-1,cv=-1;int bad=-1;const char *sr="skipped",*cr="skipped";int was_locked=locked;
  if(!locked){request q={MAGIC,i+1,gen[0],(uint32_t)a.sf,0,0};enum result s=exchange(&w[0],q,&sl,deadline,&sv);sr=result_names[s];if(s!=OK)bad=0;
   else{request p={MAGIC,i+1,gen[1],(uint32_t)a.cf,1,sv};enum result c=exchange(&w[1],p,&cl,deadline,&cv);cr=result_names[c];if(c!=OK)bad=1;}}
  uint64_t ipc_end=now_us()-origin;
  if(was_locked||bad>=0){enabled=0;streak=0;}else{if(streak<3)streak++;if(a.arm&&streak>=3)enabled=1;}
  uint64_t decision=now_us()-origin;int restarted=-1;
  if(bad>=0){if(stop(&w[bad]))goto cleanup;if(rest[bad]<1){if(start(&w[bad],w[1-bad].fd))goto cleanup;rest[bad]++;gen[bad]++;restarted=bad;}else locked=1;}
  uint64_t end=now_us()-origin;
  printf("{\"schema\":3,\"backend\":\"%s\",\"suite\":\"%s\",\"scenario\":\"%s\",\"trial\":%u,\"tick\":%u,\"deadline_us\":%u,\"delay_ms\":%u,\"sensor_fault\":\"%s\",\"controller_fault\":\"%s\",\"arm\":%u,\"sensor_result\":\"%s\",\"controller_result\":\"%s\",\"sensor_us\":%"PRIu64",\"controller_us\":%"PRIu64",\"sensor_value\":%d,\"controller_value\":%d,\"enabled\":%d,\"streak\":%u,\"locked\":%d,\"sensor_generation\":%u,\"controller_generation\":%u,\"restarted\":%d,\"begin_us\":%"PRIu64",\"ipc_end_us\":%"PRIu64",\"decision_us\":%"PRIu64",\"end_us\":%"PRIu64"}\n",backend,suite,name,trial,i,deadline*1000,delay,fault_names[a.sf],fault_names[a.cf],a.arm,sr,cr,sl,cl,sv,cv,enabled,streak,locked,gen[0],gen[1],restarted,begin,ipc_end,decision,end);
  if(fflush(stdout)==EOF)goto cleanup;
 }rc=0;
 cleanup: if(stop(&w[0]))rc=2;if(stop(&w[1]))rc=2;if(rc)fprintf(stderr,"graph lifecycle failure %s/%u\n",name,trial);return rc;
}
int main(int argc,char **argv){signal(SIGPIPE,SIG_IGN);if(argc!=2){fprintf(stderr,"usage: %s --regression|--boundary\n",argv[0]);return 2;}
 if(!strcmp(argv[1],"--regression")){for(unsigned t=0;t<10;t++)for(unsigned j=0;j<6;j++)if(graph_run("regression",names[j],cases[j],t,20,80))return 2;}
 else if(!strcmp(argv[1],"--boundary")){unsigned ds[]={10,20,40},off[]={0,1,2,3,4,5,6};for(unsigned d=0;d<3;d++)for(unsigned k=0;k<7;k++){unsigned delays[]={ds[d]/2,ds[d]-2,ds[d]-1,ds[d],ds[d]+1,ds[d]+2,ds[d]*2};for(unsigned t=0;t<10;t++)if(graph_run("boundary","delay_sweep",boundary,t,ds[d],delays[off[k]]))return 2;}}
 else return 2;
 return 0;}
