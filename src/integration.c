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
#include "service.h"
enum result {OK,TIMEOUT,IPC_ERROR,BAD_SEQ,BAD_RANGE,BAD_GENERATION};
static const char *fault_names[]={"normal","stall","crash","stale","range","generation"};
static const char *result_names[]={"ok","timeout","ipc_error","bad_seq","bad_range","bad_generation"};
#ifdef __QNXNTO__
static const char *backend="qnx-msgsend";
#else
static const char *backend="posix-socketpair";
#endif
#define MAGIC SRT_MAGIC
static int demo_defect=0;
typedef struct {pid_t pid;int fd;} worker;
static uint64_t now_us(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)){perror("clock_gettime");exit(2);}return (uint64_t)t.tv_sec*1000000u+(uint64_t)t.tv_nsec/1000u;}
static void sleep_ms(unsigned ms){struct timespec t={(time_t)(ms/1000),(long)(ms%1000)*1000000L};while(nanosleep(&t,&t)&&errno==EINTR){}}
static int ready(int fd, unsigned ms){uint64_t deadline=now_us()+ms*1000u;struct pollfd p={fd,POLLIN,0};for(;;){uint64_t t=now_us();if(t>=deadline)return 0;int rc=poll(&p,1,(int)((deadline-t+999)/1000));if(rc>=0)return rc;if(errno!=EINTR)return -1;}}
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
char fd_arg[24];if(snprintf(fd_arg,sizeof(fd_arg),"%d",f[1])<0)_exit(24);execl("./sentinel-service","sentinel-service",fd_arg,demo_defect?"defect":"clean",(char*)NULL);_exit(24);}close(f[1]);w->pid=pid;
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
static int graph_run(const char *suite,const char *name,const tick *steps,unsigned trial,unsigned deadline,unsigned delay,unsigned healthy,unsigned budget){
 worker w[2]={{-1,-1},{-1,-1}}; unsigned gen[2]={1,1}, rest[2]={0,0},streak=0;int enabled=0,locked=0,rc=2;(void)delay;
 uint64_t origin=now_us();if(start(&w[0],-1)||start(&w[1],w[0].fd))goto cleanup;
 for(unsigned i=0;i<8;i++){
  tick a=steps[i];uint64_t begin=now_us()-origin, sl=0,cl=0;int32_t sv=-1,cv=-1;int bad=-1;const char *sr="skipped",*cr="skipped";int was_locked=locked;
  if(!locked){request q={MAGIC,i+1,gen[0],(uint32_t)a.sf,0,0};enum result s=exchange(&w[0],q,&sl,deadline,&sv);sr=result_names[s];if(s!=OK)bad=0;
   else{request p={MAGIC,i+1,gen[1],(uint32_t)a.cf,1,sv};enum result c=exchange(&w[1],p,&cl,deadline,&cv);cr=result_names[c];if(c!=OK)bad=1;}}
  uint64_t ipc_end=now_us()-origin;
  if(was_locked||bad>=0){enabled=0;streak=0;}else{if(streak<healthy)streak++;if(a.arm&&streak>=healthy)enabled=1;}
  uint64_t decision=now_us()-origin;int restarted=-1;
  if(bad>=0){if(stop(&w[bad]))goto cleanup;if(rest[bad]<budget){if(start(&w[bad],w[1-bad].fd))goto cleanup;rest[bad]++;gen[bad]++;restarted=bad;}else locked=1;}
  uint64_t end=now_us()-origin;
  printf("{\"schema\":6,\"healthy_required\":%u,\"restart_budget\":%u,\"backend\":\"%s\",\"suite\":\"%s\",\"scenario\":\"%s\",\"trial\":%u,\"tick\":%u,\"deadline_us\":%u,\"delay_ms\":%u,\"sensor_fault\":\"%s\",\"controller_fault\":\"%s\",\"arm\":%u,\"sensor_result\":\"%s\",\"controller_result\":\"%s\",\"sensor_us\":%"PRIu64",\"controller_us\":%"PRIu64",\"sensor_value\":%d,\"controller_value\":%d,\"enabled\":%d,\"streak\":%u,\"locked\":%d,\"sensor_generation\":%u,\"controller_generation\":%u,\"restarted\":%d,\"begin_us\":%"PRIu64",\"ipc_end_us\":%"PRIu64",\"decision_us\":%"PRIu64",\"end_us\":%"PRIu64"}\n",healthy,budget,backend,suite,name,trial,i,deadline*1000,delay,fault_names[a.sf],fault_names[a.cf],a.arm,sr,cr,sl,cl,sv,cv,enabled,streak,locked,gen[0],gen[1],restarted,begin,ipc_end,decision,end);
  if(fflush(stdout)==EOF)goto cleanup;
 }rc=0;
 cleanup: if(stop(&w[0]))rc=2;if(stop(&w[1]))rc=2;if(rc)fprintf(stderr,"graph lifecycle failure %s/%u\n",name,trial);return rc;
}
/* Fully parse and validate before starting workers. Bounded plain-text replay format. */
#define MAX_CASES 160
struct plan {unsigned id,h,b,defect; tick steps[8];};
static int parse(char *line,struct plan *p,unsigned expected){
 unsigned v[28];char *t=line,*e;for(unsigned i=0;i<28;i++){while(*t==' '||*t=='\t')t++;if(*t<'0'||*t>'9')return -1;errno=0;unsigned long x=strtoul(t,&e,10);if(errno||x>1000||(*e!=' '&&*e!='\t'&&*e!='\r'&&*e!='\n'&&*e!='\0'))return -1;v[i]=(unsigned)x;t=e;}while(*t==' '||*t=='\t'||*t=='\r'||*t=='\n')t++;if(*t||v[0]!=expected||v[1]!=3||(v[2]!=1&&v[2]!=2)||v[3]>1)return -1;
 p->id=v[0];p->h=v[1];p->b=v[2];p->defect=v[3];for(unsigned i=0;i<8;i++){unsigned *a=&v[4+3*i];if(a[0]>5||a[1]>5||a[2]>1)return -1;p->steps[i]=(tick){(enum fault)a[0],(enum fault)a[1],a[2]};}return 0;
}
int main(int argc,char **argv){
 signal(SIGPIPE,SIG_IGN);if(argc!=2||strcmp(argv[1],"--regression"))return 2;
 FILE *f=fopen("scenarios.srt6","r");if(!f){perror("scenarios.srt6");return 2;}struct plan p[MAX_CASES];unsigned n=0;char line[1024];while(fgets(line,sizeof(line),f)){if(n==MAX_CASES||!strchr(line,'\n')||parse(line,&p[n],n)){fprintf(stderr,"invalid scenario line %u\n",n+1);fclose(f);return 2;}n++;}if(ferror(f)||!n){fclose(f);return 2;}fclose(f);
 for(unsigned i=0;i<n;i++){demo_defect=(int)p[i].defect;if(graph_run("integration",demo_defect?"demo_defect":"generated",p[i].steps,p[i].id,20,80,p[i].h,p[i].b))return 2;}return 0;
}
