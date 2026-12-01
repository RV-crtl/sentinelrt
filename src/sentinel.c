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
/* Bounded configuration; no external service attachment. */
#define MAX_SCENARIOS 16
#define MAX_STEPS 64
#define MAX_TRIALS 100
#define NAME_LEN 32
typedef struct {enum fault fault; unsigned arm;} action;
typedef struct {char name[NAME_LEN]; unsigned count; action steps[MAX_STEPS];} scenario;
typedef struct {char name[NAME_LEN]; unsigned deadline_ms,healthy,restart_limit,stall_ms,overshoot_us,decision_budget_us,lifecycle_budget_us,trials,count; scenario cases[MAX_SCENARIOS];} contract;
static unsigned stall_ms=160;
#define MAGIC UINT32_C(0x534e5431)
typedef struct {uint32_t magic,seq,generation,fault;} request;
typedef struct {uint32_t magic,seq,generation; int32_t value;} reply;
typedef struct {pid_t pid;int fd;} worker;
static uint64_t now_us(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)){perror("clock_gettime");exit(2);}return (uint64_t)t.tv_sec*1000000u+(uint64_t)t.tv_nsec/1000u;}
static void sleep_ms(unsigned ms){struct timespec t={(time_t)(ms/1000),(long)(ms%1000)*1000000L};while(nanosleep(&t,&t)&&errno==EINTR){}}
static int ready(int fd, unsigned ms){uint64_t deadline=now_us()+ms*1000u;struct pollfd p={fd,POLLIN,0};for(;;){uint64_t t=now_us();if(t>=deadline)return 0;int rc=poll(&p,1,(int)((deadline-t+999)/1000));if(rc>=0)return rc;if(errno!=EINTR)return -1;}}
static reply compute(request q){if(q.fault==STALL)sleep_ms(stall_ms);if(q.fault==CRASH)_exit(17);reply r={MAGIC,q.seq,q.generation,42};if(q.fault==STALE)r.seq--;if(q.fault==RANGE)r.value=999;if(q.fault==GENERATION)r.generation--;return r;}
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
static enum result exchange(worker *w,request q,uint64_t *elapsed,unsigned deadline_ms){reply r={0};uint64_t t=now_us();enum result status=OK;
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
return OK;}

/* Format: contract NAME deadline_ms healthy restart_limit stall_ms overshoot_us decision_us lifecycle_us trials
 * scenario NAME normal:0 stall:0 normal:1 ...
 * The parser fails closed before any worker is created. */
static int name_ok(const char *s){size_t n=strlen(s);if(!n||n>=NAME_LEN)return 0;for(size_t i=0;i<n;i++){char c=s[i];if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'))return 0;}return 1;}
static int number(const char *s,unsigned lo,unsigned hi,unsigned *out){if(!s||!*s)return -1;for(const char *q=s;*q;q++)if(*q<'0'||*q>'9')return -1;char *end;errno=0;unsigned long v=strtoul(s,&end,10);if(errno||*end||v<lo||v>hi)return -1;*out=(unsigned)v;return 0;}
static int parse(const char *path,contract *c){FILE *f=fopen(path,"r");if(!f){perror(path);return -1;}/* Reject binary/control input and non-ASCII before tokenization. */
 int ch;while((ch=fgetc(f))!=EOF){if(ch!=9&&ch!=10&&ch!=13&&(ch<32||ch>126)){fclose(f);fprintf(stderr,"Invalid contract byte\n");return -1;}}if(ferror(f)||fseek(f,0,SEEK_SET)){fclose(f);return -1;}
 char line[4096];unsigned lineno=0;int header=0,ok=0;while(fgets(line,sizeof(line),f)){lineno++;if(!strchr(line,'\n')&&!feof(f))goto done;char *save=NULL,*tok=strtok_r(line," \t\r\n",&save);if(!tok||tok[0]=='#')continue;
 if(!header){if(strcmp(tok,"contract"))goto done;tok=strtok_r(NULL," \t\r\n",&save);if(!tok||!name_ok(tok))goto done;strcpy(c->name,tok);unsigned *fields[]={&c->deadline_ms,&c->healthy,&c->restart_limit,&c->stall_ms,&c->overshoot_us,&c->decision_budget_us,&c->lifecycle_budget_us,&c->trials};unsigned lo[]={5,1,0,1,0,0,0,1},hi[]={500,32,8,2000,500000,500000,2000000,MAX_TRIALS};for(unsigned i=0;i<8;i++)if(number(strtok_r(NULL," \t\r\n",&save),lo[i],hi[i],fields[i]))goto done;if(strtok_r(NULL," \t\r\n",&save)||c->stall_ms<=c->deadline_ms)goto done;header=1;continue;}
 if(strcmp(tok,"scenario")||c->count>=MAX_SCENARIOS)goto done;
 scenario *sc=&c->cases[c->count];tok=strtok_r(NULL," \t\r\n",&save);if(!tok||!name_ok(tok))goto done;for(unsigned i=0;i<c->count;i++)if(!strcmp(tok,c->cases[i].name))goto done;strcpy(sc->name,tok);
 while((tok=strtok_r(NULL," \t\r\n",&save))){if(sc->count>=MAX_STEPS)goto done;char *sep=strchr(tok,':');if(!sep)goto done;*sep++=0;unsigned arm;if(strlen(sep)!=1||number(sep,0,1,&arm))goto done;unsigned i;for(i=0;i<6;i++)if(!strcmp(tok,fault_names[i]))break;if(i==6)goto done;sc->steps[sc->count++]=(action){(enum fault)i,arm};}
 if(!sc->count)goto done;
 c->count++;
 }if(!ferror(f)&&header&&c->count)ok=1;
 done:fclose(f);if(!ok)fprintf(stderr,"Invalid contract at line %u (%s)\n",lineno,path);return ok?0:-1;}
static int run(const contract *c,const scenario *sc,unsigned trial){worker w={-1,-1};uint64_t origin=now_us();if(start(&w)){fprintf(stderr,"worker startup failed (%s %u)\n",sc->name,trial);return 2;}uint64_t startup_us=now_us()-origin;unsigned gen=1,streak=0,restarts=0;int enabled=0,locked=0;
 for(unsigned step=0;step<sc->count;step++){
  action a=sc->steps[step];int restarted=0,was_locked=locked;uint64_t elapsed=0,begin=now_us()-origin;enum result res=IPC_ERROR;
  if(!was_locked){request q={MAGIC,step+1,gen,(uint32_t)a.fault};res=exchange(&w,q,&elapsed,c->deadline_ms);}
  uint64_t ipc_end=now_us()-origin;
  if(!was_locked&&res==OK){if(streak<c->healthy)streak++;if(a.arm&&streak>=c->healthy)enabled=1;}
  else{enabled=0;streak=0;}
  /* Timestamp the logical command decision before any worker lifecycle action. */
  uint64_t decision=now_us()-origin;
  if(!was_locked&&res!=OK){if(stop(&w)){fprintf(stderr,"worker stop failed (%s %u)\n",sc->name,trial);return 2;}if(restarts<c->restart_limit){if(start(&w)){fprintf(stderr,"worker restart failed (%s %u)\n",sc->name,trial);return 2;}restarts++;gen++;restarted=1;}else locked=1;}
  uint64_t end=now_us()-origin;
  printf("{\"schema\":2,\"backend\":\"%s\",\"contract\":\"%s\",\"scenario\":\"%s\",\"trial\":%u,\"step\":%u,\"injected\":\"%s\",\"result\":\"%s\",\"latency_us\":%"PRIu64",\"deadline_us\":%u,\"arm_request\":%u,\"healthy_streak\":%u,\"enabled\":%d,\"generation\":%u,\"restarted\":%d,\"restarts\":%u,\"locked\":%d,\"startup_us\":%"PRIu64",\"begin_us\":%"PRIu64",\"ipc_end_us\":%"PRIu64",\"decision_us\":%"PRIu64",\"end_us\":%"PRIu64"}\n",backend,c->name,sc->name,trial,step,fault_names[a.fault],was_locked?"locked":result_names[res],elapsed,c->deadline_ms*1000,a.arm,streak,enabled,gen,restarted,restarts,locked,startup_us,begin,ipc_end,decision,end);
  if(fflush(stdout)==EOF){stop(&w);return 2;}
 }return stop(&w)?2:0;}
int main(int argc,char **argv){static contract c={0};if(argc!=3||strcmp(argv[1],"--contract")){fprintf(stderr,"Usage: %s --contract PATH\n",argv[0]);return 2;}if(parse(argv[2],&c))return 2;stall_ms=c.stall_ms;signal(SIGPIPE,SIG_IGN);for(unsigned t=0;t<c.trials;t++)for(unsigned j=0;j<c.count;j++)if(run(&c,&c.cases[j],t))return 2;return 0;}
