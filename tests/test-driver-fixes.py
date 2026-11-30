#!/usr/bin/env python3
"""Run focused host checks on functions extracted from a patched kernel tree.

Usage: python3 tests/test-driver-fixes.py /path/to/kernel
Requires a host GCC with AddressSanitizer and UBSan. This does not test hardware.
"""
import pathlib
import subprocess
import sys
import tempfile

root = pathlib.Path(sys.argv[1])

def function(path, name):
    source = (root / path).read_bytes().decode('latin1').replace('\r\n', '\n')
    start = source.index(name)
    start = source.rfind('\n', 0, start) + 1
    end = source.index('\n}', start) + 2
    return source[start:end]

common = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <sys/types.h>
#include <errno.h>
#define PAGE_SIZE 4096
static int scnprintf(char *buf, size_t size, const char *fmt, ...) {
    va_list ap; va_start(ap, fmt);
    int n = vsnprintf(buf, size, fmt, ap); va_end(ap);
    return n < (int)size ? n : (size ? (int)size - 1 : 0);
}
'''

cases = {}
ilitek = 'drivers/input/touchscreen/mediatek/ili9881x/ili9881x_mp.c'
cases['ilitek'] = common + r'''
#define MP_TEST_ITEM 50
#define MAX_SECTION_NUM 100
#define MP_DATA_FAIL -1
#define ILI_ERR(...) ((void)0)
#define ILI_INFO(...) ((void)0)
struct run_index { int count; int index[MP_TEST_ITEM]; };
static struct { struct run_index value; unsigned char guard[32]; } fixture;
#define ri (fixture.value)
static char seq_item[MAX_SECTION_NUM][64];
static struct { const char *desp; int run; bool lcm; int item_result; } tItems[MP_TEST_ITEM];
static char csv_name[128];
static struct { int mp_ret_len; } state, *ilits = &state;
static int ipio_strcmp(const char *a, const char *b) { return strcmp(a, b); }
static void parser_get_int_data(const char *a, const char *b, char *out, size_t n) {
    (void)a; (void)b; snprintf(out, n, "1");
}
#define ili_katoi atoi
''' + function(ilitek, 'static int mp_sort_item(') + '\n' + function(ilitek, 'static void mp_copy_ret_to_apk(') + r'''
int main(void) {
    memset(&fixture, 0xa5, sizeof(fixture));
    for (int i = 0; i < MP_TEST_ITEM; i++) {
        tItems[i].desp = i ? "unused" : "test"; tItems[i].lcm = true;
    }
    strcpy(seq_item[0], "test");
    assert(mp_sort_item(true) == 0 && ri.count == 1);
    for (int i=0; i<MP_TEST_ITEM; i++) assert(ri.index[i] == 0);
    for (int i=0; i<MAX_SECTION_NUM; i++) strcpy(seq_item[i], "test");
    assert(mp_sort_item(true) == -EINVAL && ri.count == MP_TEST_ITEM);
    for (size_t i=0; i<sizeof(fixture.guard); i++) assert(fixture.guard[i] == 0xa5);
    char description[500]; memset(description, 'x', sizeof(description)-1); description[499]=0;
    for (int i=0; i<MP_TEST_ITEM; i++) { ri.index[i]=i; tItems[i].desp=description; }
    struct { char buf[PAGE_SIZE]; unsigned char guard[32]; } output;
    memset(&output, 0xa5, sizeof(output));
    mp_copy_ret_to_apk(output.buf);
    assert(ilits->mp_ret_len == PAGE_SIZE-1);
    assert((unsigned char)output.buf[0] == 0xa5 && (unsigned char)output.buf[1] == 0xa5);
    assert(output.buf[PAGE_SIZE-1] == 0);
    for (size_t i=0; i<sizeof(output.guard); i++) assert(output.guard[i] == 0xa5);
    return 0;
}
'''

for variant in ('focaltech_touch', 'focaltech_hd_touch', 'focaltech_fhd_touch'):
    cases[variant] = common + r'''
#define FTS_DEBUG(...) ((void)0)
#define RWREG_OP_READ 0
#define RWREG_OP_WRITE 1
struct device { int unused; }; struct device_attribute { int unused; };
struct input_dev { int mutex; };
static struct input_dev input;
static struct { struct input_dev *input_dev; } data = {&input}, *fts_data = &data;
static struct { int type,reg,len,val,res; char *opbuf; } rw_op;
#define mutex_lock(x) ((void)(x))
#define mutex_unlock(x) ((void)(x))
''' + function(f'drivers/input/touchscreen/mediatek/{variant}/focaltech_ex_fun.c', 'static ssize_t fts_tprwreg_show(') + r'''
int main(void) {
    char values[5000]; memset(values, 0x7f, sizeof(values));
    rw_op.opbuf=values; rw_op.reg=1;
    struct { char buf[PAGE_SIZE]; unsigned char guard[32]; } output;
    for (int mode=0; mode<2; mode++) {
        rw_op.type=mode; rw_op.len=sizeof(values); rw_op.res=0;
        memset(&output, 0xa5, sizeof(output));
        ssize_t n=fts_tprwreg_show(NULL,NULL,output.buf);
        assert(n == PAGE_SIZE-1 && output.buf[n] == 0);
        for (size_t i=0; i<sizeof(output.guard); i++) assert(output.guard[i] == 0xa5);
    }
    return 0;
}
'''

cases['virtual-key-setting'] = common + r'''
#define TPD_VIRTUAL_KEY_MAX 4
static unsigned int tpd_keycnt;
static int tpd_keys[TPD_VIRTUAL_KEY_MAX];
static int tpd_keys_dim[TPD_VIRTUAL_KEY_MAX][4];
''' + function('drivers/input/touchscreen/mediatek/tpd_button.c', 'void tpd_button_setting(') + r'''
int main(void) {
    int keys[4] = {1,2,3,4}, dimensions[4][4] = {{10,20,30,40}};
    tpd_button_setting(4,keys,dimensions);
    assert(tpd_keycnt == 4 && !memcmp(keys,tpd_keys,sizeof(keys)));
    assert(!memcmp(dimensions,tpd_keys_dim,sizeof(dimensions)));
    tpd_button_setting(5,keys,dimensions); assert(tpd_keycnt == 0);
    tpd_button_setting(-1,keys,dimensions); assert(tpd_keycnt == 0);
    tpd_button_setting(1,NULL,dimensions); assert(tpd_keycnt == 0);
    tpd_button_setting(0,NULL,NULL); assert(tpd_keycnt == 0);
    return 0;
}
'''

node = 'drivers/input/touchscreen/mediatek/ili9881x/ili9881x_node.c'
cases['ilitek-proc-read'] = common + r'''
typedef unsigned char u8;
typedef short s16;
typedef int s32;
#define __user
#define ILI_ERR(...) ((void)0)
#define ILI_INFO(...) ((void)0)
#define printk(...) ((void)0)
#define WQ_ESD 0
#define WQ_BAT 1
#define DISABLE 0
#define ENABLE 1
#define OFF 0
#define ON 1
#define GFP_KERNEL 0
#define P5_X_DEBUG_MODE_PACKET_LENGTH 1024
#define USER_STR_BUFF PAGE_SIZE
#define ERR_ALLOC_MEM(p) (!(p))
#define mutex_lock(x) ((void)(x))
#define mutex_unlock(x) ((void)(x))
#define msleep(x) ((void)(x))
struct file { int unused; };
static struct { unsigned char data[PAGE_SIZE]; unsigned char guard[32]; } output;
#define g_user_buf output.data
static void ili_wq_ctrl(int a, int b) { (void)a; (void)b; }
static void *kcalloc(size_t a, size_t b, int flags) { (void)flags; return calloc(a,b); }
static void ipio_kfree(void **p) { free(*p); *p=NULL; }
static int wrapper(u8 *a, int b, u8 *dest, int n, int c, int d) {
    (void)a; (void)b; (void)c; (void)d;
    if (dest) memset(dest, 0, n);
    return 0;
}
static struct { int ych_num,xch_num,touch_mutex; int (*wrapper)(u8*,int,u8*,int,int,int); }
    state={2,2,0,wrapper}, *ilits=&state;
static ssize_t simple_read_from_buffer(void *to, size_t n, loff_t *pos, const void *from, size_t available) {
    size_t count = available < n ? available : n;
    memcpy(to, (const char *)from + *pos, count); *pos += count; return count;
}
''' + function(node, 'static ssize_t ilitek_proc_get_delta_data_read(') + '\n' + function(node, 'static ssize_t ilitek_proc_fw_get_raw_data_read(') + r'''
int main(void) {
    struct { char data[PAGE_SIZE]; unsigned char guard[32]; } user;
    for (int raw=0; raw<2; raw++) {
        for (int small=0; small<2; small++) {
            memset(&output,0xa5,sizeof(output)); memset(&user,0xa5,sizeof(user));
            loff_t pos=0; size_t n=small ? 1 : PAGE_SIZE;
            ssize_t ret=raw ? ilitek_proc_fw_get_raw_data_read(NULL,user.data,n,&pos)
                           : ilitek_proc_get_delta_data_read(NULL,user.data,n,&pos);
            assert(ret>0 && ret<=(ssize_t)n && pos==ret);
            for (size_t i=0;i<sizeof(output.guard);i++) assert(output.guard[i]==0xa5);
            for (size_t i=0;i<sizeof(user.guard);i++) assert(user.guard[i]==0xa5);
            if (small) assert((unsigned char)user.data[1]==0xa5);
        }
    }
    return 0;
}
'''

msg28xx = 'drivers/input/touchscreen/mediatek/msg28xx/new_mp_test/mp_main.c'
cases['msg28xx-notch-range'] = common + r'''
typedef unsigned short u16;
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define mp_info(...) ((void)0)
static struct {
    struct { int numDrv, numSen; } sensorInfo;
    int Open_Swt, Open_Cbg2deltac_ratio, Open_Csig_Vari_Up, Open_Csig_Vari_Low;
    int Open_Csig_Vari_Notch_Up, Open_Csig_Vari_Notch_Low;
} data, *mp_test_data = &data;
static int mp_test_data_avg(int *values, int n) {
    int total=0; for (int i=0; i<n; i++) total+=values[i]; return total/n;
}
static void DebugShowArray2(void *a, u16 b, int c, int d, int e) {
    (void)a; (void)b; (void)c; (void)d; (void)e;
}
''' + function(msg28xx, 'static void mp_calc_golden_range_new(') + '\n' + function(msg28xx, 'static void mp_calc_golden_range(') + r'''
int main(void) {
    int golden[528], max[528], min[528];
    for (int i=0; i<528; i++) golden[i]=100;
    data.sensorInfo.numDrv=1; data.sensorInfo.numSen=528;
    data.Open_Swt=100; data.Open_Csig_Vari_Up=10; data.Open_Csig_Vari_Low=5;
    data.Open_Csig_Vari_Notch_Up=30; data.Open_Csig_Vari_Notch_Low=10;
    mp_calc_golden_range(golden,10,0,max,min,528);
    assert(max[0]==130 && max[1]==120 && max[527]==130);
    assert(min[0]==90 && min[1]==90);
    return 0;
}
'''

ini = 'drivers/input/touchscreen/mediatek/focaltech_touch/focaltech_test/focaltech_test_ini.c'
factory = 'drivers/input/touchscreen/mediatek/focaltech_touch/focaltech_test/focaltech_test.c'
cases['focaltech-file-paths'] = common + r'''
#include <fcntl.h>
#define FTS_TEST_FUNC_ENTER() ((void)0)
#define FTS_TEST_FUNC_EXIT() ((void)0)
#define FTS_TEST_ERROR(...) ((void)0)
#define FTS_INI_FILE_PATH "/sdcard/"
#define FTS_DATA_FILE_PATH "/sdcard/"
#define IS_ERR(p) (!(p))
#define KERNEL_DS 0
typedef int mm_segment_t;
struct inode { off_t i_size; } inode={3};
struct file { struct inode *f_inode; } file={&inode};
static int opened;
static struct file *filp_open(const char *path, int a, int b) {
    (void)a; (void)b; assert(strlen(path)<128); opened++; return &file;
}
static void filp_close(struct file *f, void *p) { (void)f; (void)p; }
static mm_segment_t get_fs(void) { return 0; }
static void set_fs(mm_segment_t fs) { (void)fs; }
static void vfs_read(struct file *f, char *buf, size_t n, loff_t *pos) {
    (void)f; (void)pos; assert(n==3); memcpy(buf,"abc",n);
}
static void vfs_write(struct file *f, char *buf, size_t n, loff_t *pos) {
    (void)f; (void)buf; (void)n; (void)pos;
}
''' + function(ini, 'static int fts_test_get_ini_size(') + '\n' + function(ini, 'static int fts_test_read_ini_data(') + '\n' + function(factory, 'static int fts_test_save_test_data(') + r'''
int main(void) {
    char name[128], buf[3]; memset(name,'x',127); name[127]=0;
    assert(fts_test_get_ini_size(name)==-ENAMETOOLONG);
    assert(fts_test_read_ini_data(name,buf)==-ENAMETOOLONG);
    assert(fts_test_save_test_data(name,buf,3)==-ENAMETOOLONG);
    assert(opened==0);
    assert(fts_test_get_ini_size("fiji.ini")==3);
    assert(fts_test_read_ini_data("fiji.ini",buf)==0 && !memcmp(buf,"abc",3));
    assert(fts_test_save_test_data("fiji.csv",buf,3)==0);
    assert(opened==3);
    return 0;
}
'''

with tempfile.TemporaryDirectory(prefix='fiji-driver-tests-') as folder:
    for name, source in cases.items():
        path = pathlib.Path(folder) / f'{name}.c'
        path.write_text(source)
        binary = path.with_suffix('')
        subprocess.run(['gcc', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
                        '-Wno-unused-parameter', '-Wno-unused-function', '-Wno-sign-compare',
                        '-Wno-pointer-sign',  # Match the legacy kernel's byte-buffer convention.
                        '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
                        str(path), '-o', str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
        print(f'PASS {name}', flush=True)
