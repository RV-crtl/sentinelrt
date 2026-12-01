#define _POSIX_C_SOURCE 200809L
/* Bounded, normal-priority CPU interference for the synthetic graph runner.
 * No affinity, RT priority, system policy changes, or physical control. */
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <unistd.h>
#include <signal.h>
#include <poll.h>
#include <sys/wait.h>
#include <time.h>
#include <string.h>
#define MAX_WORKERS 8
static volatile sig_atomic_t interrupted=0;
static void halt(int sig){(void)sig;interrupted=1;}
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))_exit(90);return (uint64_t)t.tv_sec*1000000u+(uint64_t)t.tv_nsec/1000u;}
static void pause_ms(void){struct timespec t={0,10000000};(void)nanosleep(&t,NULL);}
static int number(const char *s,unsigned lo,unsigned hi,unsigned *out){char *end;errno=0;unsigned long v=strtoul(s,&end,10);if(errno||!s[0]||*end||v<lo||v>hi)return -1;*out=(unsigned)v;return 0;}
static int read_exact(int fd,void *dst,size_t n){unsigned char *p=dst;uint64_t until=now()+3000000;while(n){uint64_t t=now();if(t>=until)return -1;struct pollfd a={fd,POLLIN,0};int rc=poll(&a,1,(int)((until-t+999)/1000));if(rc<0&&errno==EINTR)continue;if(rc<=0)return -1;ssize_t got=read(fd,p,n);if(got<0&&errno==EINTR)continue;if(got<=0)return -1;p+=got;n-=(size_t)got;}return 0;}
static int write_exact(int fd,const void *src,size_t n){const unsigned char *p=src;while(n){ssize_t got=write(fd,p,n);if(got<0&&errno==EINTR)continue;if(got<=0)return -1;p+=got;n-=(size_t)got;}return 0;}
struct report{uint64_t wall_us,cpu_us,iterations;uint32_t checksum;int bounded;};
static void burn(int fd,unsigned seconds,unsigned id){
 unsigned char ready=1;uint64_t start=now(),until=start+(uint64_t)seconds*1000000;clock_t cpu=clock();volatile uint32_t x=0x9e3779b9u+id;uint64_t count=0;
 if(write_exact(fd,&ready,1))_exit(91);
 while(!interrupted&&now()<until){for(unsigned k=0;k<8192;k++){x^=x<<13;x^=x>>17;x^=x<<5;}count+=8192;}
 clock_t end=clock();struct report r={now()-start,(cpu==(clock_t)-1||end==(clock_t)-1||end<cpu)?0:(uint64_t)((double)(end-cpu)*1000000.0/CLOCKS_PER_SEC),count,x,!interrupted};
 if(write_exact(fd,&r,sizeof(r)))_exit(92);
 close(fd);_exit(0);
}
static int reap(pid_t pid,int *status,unsigned ms){uint64_t until=now()+(uint64_t)ms*1000;for(;;){pid_t got=waitpid(pid,status,WNOHANG);if(got==pid)return 0;if(got<0&&errno!=EINTR)return -1;if(now()>=until)return 1;pause_ms();}}
int main(int argc,char **argv){
 unsigned n,seconds;if(argc!=6||number(argv[1],0,MAX_WORKERS,&n)||number(argv[2],5,120,&seconds)||(strcmp(argv[4],"regression")&&strcmp(argv[4],"boundary"))){fprintf(stderr,"usage: %s WORKERS(0..8) LIMIT_SECONDS(5..120) GRAPH_PATH regression|boundary REPORT_JSON\n",argv[0]);return 2;}
 struct sigaction sa;memset(&sa,0,sizeof(sa));sa.sa_handler=halt;sigemptyset(&sa.sa_mask);if(sigaction(SIGINT,&sa,NULL)||sigaction(SIGTERM,&sa,NULL))return 2;
 pid_t workers[MAX_WORKERS]={0},graph=-1;int rd[MAX_WORKERS],valid[MAX_WORKERS]={0};struct report reports[MAX_WORKERS]={{0}};for(unsigned i=0;i<MAX_WORKERS;i++)rd[i]=-1;
 FILE *out=fopen(argv[5],"w");if(!out){perror("report");return 2;}
 unsigned started=0,ready_count=0;int graph_exit=-1,expired=0,ok=0;uint64_t elapsed=0,start=0;
 for(unsigned i=0;i<n;i++){int p[2];if(pipe(p))goto done;pid_t pid=fork();if(pid<0){close(p[0]);close(p[1]);goto done;}if(pid==0){close(p[0]);for(unsigned j=0;j<i;j++)if(rd[j]>=0)close(rd[j]);burn(p[1],seconds,i);_exit(93);}close(p[1]);workers[i]=pid;rd[i]=p[0];started++;unsigned char ready=0;if(read_exact(rd[i],&ready,1)||ready!=1)goto done;ready_count++;}
 if(interrupted)goto done;
 start=now();graph=fork();if(graph<0)goto done;if(graph==0){for(unsigned i=0;i<n;i++)close(rd[i]);if(setpgid(0,0))_exit(94);signal(SIGINT,SIG_DFL);signal(SIGTERM,SIG_DFL);char flag[32];if(snprintf(flag,sizeof(flag),"--%s",argv[4])<0)_exit(95);execl(argv[3],argv[3],flag,(char*)NULL);_exit(96);}
 /* Child creates its own group before exec; parent also attempts it to avoid a race. */
 (void)setpgid(graph,graph);uint64_t until=start+(uint64_t)seconds*1000000;int status=0;
 for(;;){pid_t r=waitpid(graph,&status,WNOHANG);if(r==graph){graph_exit=WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);graph=-1;break;}if(r<0&&errno!=EINTR)break;if(interrupted||now()>=until){expired=1;break;}pause_ms();}
 elapsed=now()-start;ok=graph_exit==0&&!expired&&!interrupted;
 done:
 if(graph>0){(void)kill(-graph,SIGKILL);(void)kill(graph,SIGKILL);int status2;(void)reap(graph,&status2,1000);}
 for(unsigned i=0;i<started;i++)(void)kill(workers[i],SIGTERM);
 for(unsigned i=0;i<started;i++){int status2=0;valid[i]=read_exact(rd[i],&reports[i],sizeof(reports[i]))==0;close(rd[i]);if(reap(workers[i],&status2,1000)){(void)kill(workers[i],SIGKILL);(void)reap(workers[i],&status2,1000);valid[i]=0;}if(!valid[i]||!WIFEXITED(status2)||WEXITSTATUS(status2)||reports[i].bounded||reports[i].iterations==0||reports[i].cpu_us==0)ok=0;}
 if(ready_count!=n)ok=0;
 fprintf(out,"{\"schema\":1,\"suite\":\"%s\",\"requested_workers\":%u,\"ready_workers\":%u,\"limit_seconds\":%u,\"graph_exit\":%d,\"expired\":%d,\"interrupted\":%d,\"graph_wall_us\":%"PRIu64",\"workers\":[",argv[4],n,ready_count,seconds,graph_exit,expired,(int)interrupted,elapsed);
 for(unsigned i=0;i<started;i++)fprintf(out,"%s{\"id\":%u,\"valid\":%d,\"wall_us\":%"PRIu64",\"cpu_us\":%"PRIu64",\"iterations\":%"PRIu64",\"checksum\":%u,\"expired\":%d}",i?",":"",i,valid[i],reports[i].wall_us,reports[i].cpu_us,reports[i].iterations,reports[i].checksum,reports[i].bounded);
 fprintf(out,"],\"result\":\"%s\"}\n",ok?"PASS":"FAIL");if(fclose(out))ok=0;return ok?0:2;
}
