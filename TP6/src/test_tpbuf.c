// SPDX-License-Identifier: GPL-2.0
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include "tpbuf_ioctl.h"

enum { SIZE = 1024, REPEATS = 200 };
static const char *node = "/dev/tpbuf";
static pthread_barrier_t sync_threads;

static void verify(int test, const char *expression)
{
	if (!test) {
		fprintf(stderr, "ECHEC %s (errno=%d, %s)\n",
			expression, errno, strerror(errno));
		exit(1);
	}
}

#define MUST(expr) verify((expr), #expr)

static void rendezvous(void)
{
	int rc = pthread_barrier_wait(&sync_threads);
	MUST(rc == 0 || rc == PTHREAD_BARRIER_SERIAL_THREAD);
}

static int open_dev(void)
{
	int fd = open(node, O_RDWR);
	MUST(fd >= 0);
	return fd;
}

static int same(const unsigned char *p, unsigned char c, size_t n)
{
	for (size_t i = 0; i < n; i++)
		if (p[i] != c)
			return 0;
	return 1;
}

static void standard(void)
{
	int fd = open_dev(), length;
	char msg[8] = {0};
	char large[1200];

	MUST(ioctl(fd, TPBUF_RAZ) == 0);
	MUST(lseek(fd, 0, SEEK_SET) == 0);
	MUST(write(fd, "bonjour", 7) == 7);
	MUST(lseek(fd, 0, SEEK_CUR) == 7);
	MUST(lseek(fd, 0, SEEK_END) == 7);
	MUST(lseek(fd, 0, SEEK_SET) == 0);
	MUST(read(fd, msg, 2) == 2);
	MUST(lseek(fd, 0, SEEK_CUR) == 2);
	MUST(read(fd, msg + 2, 5) == 5);
	MUST(read(fd, msg, 1) == 0);
	MUST(strcmp(msg, "bonjour") == 0);
	printf("lseek SET/CUR/END; read = 2 + 5, contenu=%s, puis EOF=0\n", msg);

	MUST(ioctl(fd, TPBUF_LONGUEUR, &length) == 0 && length == 7);
	printf("ioctl LONGUEUR = %d\n", length);
	MUST(ioctl(fd, TPBUF_RAZ) == 0);
	MUST(ioctl(fd, TPBUF_LONGUEUR, &length) == 0 && length == 0);
	MUST(lseek(fd, 0, SEEK_CUR) == 7);
	printf("ioctl RAZ: longueur = %d, position reste 7\n", length);

	MUST(lseek(fd, 0, SEEK_SET) == 0);
	memset(large, 'X', sizeof large);
	ssize_t written = write(fd, large, sizeof large);
	MUST(written == SIZE);
	MUST(write(fd, large, 10) == -1 && errno == ENOSPC);
	printf("write 1200 -> %zd; write suivant -> ENOSPC (%d)\n", written, ENOSPC);
	MUST(ioctl(fd, _IO(TPBUF_MAGIC, 99), 0) == -1 && errno == ENOTTY);
	MUST(ioctl(fd, _IO('z', 0), 0) == -1 && errno == ENOTTY);
	printf("ioctl inconnu, avec et sans le bon magic -> ENOTTY (%d)\n", ENOTTY);

	MUST(ioctl(fd, TPBUF_RAZ) == 0);
	MUST(lseek(fd, 5, SEEK_SET) == 5);
	MUST(write(fd, "a", 1) == 1);
	memset(msg, 0xff, sizeof msg);
	MUST(pread(fd, msg, 6, 0) == 6);
	MUST(same((unsigned char *)msg, 0, 5) && msg[5] == 'a');
	printf("ecart apres seek: cinq octets nuls puis a\n");
	MUST(close(fd) == 0);
}

struct actor {
	int write_side;
	unsigned char letter;
};

static void *whole_io(void *arg)
{
	const struct actor *role = arg;
	int fd = open_dev();
	unsigned char data[SIZE];

	memset(data, role->letter, sizeof data);
	rendezvous();
	for (int i = 0; i < REPEATS; ++i) {
		if (role->write_side) {
			MUST(pwrite(fd, data, sizeof data, 0) == SIZE);
		} else {
			MUST(pread(fd, data, sizeof data, 0) == SIZE);
			MUST(data[0] == 'A' || data[0] == 'B');
			MUST(same(data, data[0], sizeof data));
		}
	}
	MUST(close(fd) == 0);
	return NULL;
}

static void concurrence(void)
{
	int fd = open_dev();
	unsigned char data[SIZE];
	pthread_t workers[4];
	struct actor args[] = {{1, 'A'}, {1, 'B'}, {0, 0}, {0, 0}};

	memset(data, 'A', sizeof data);
	MUST(pwrite(fd, data, sizeof data, 0) == SIZE);
	MUST(pthread_barrier_init(&sync_threads, NULL, 4) == 0);
	for (size_t i = 0; i < 4; ++i)
		MUST(pthread_create(workers + i, NULL, whole_io, args + i) == 0);
	for (size_t i = 0; i < 4; ++i)
		MUST(pthread_join(workers[i], NULL) == 0);
	MUST(pthread_barrier_destroy(&sync_threads) == 0);
	MUST(close(fd) == 0);
	printf("Concurrence: 400 ecritures, 400 lectures homogenes sur %d octets.\n", SIZE);
}

static void *publier_bloc(void *arg)
{
	(void)arg;
	int fd = open_dev();
	unsigned char data[SIZE];

	memset(data, 'B', sizeof data);
	rendezvous();
	MUST(pwrite(fd, data, SIZE, 0) == SIZE);
	MUST(close(fd) == 0);
	return NULL;
}

static void demontrer_fractionnement(void)
{
	int fd = open_dev();
	unsigned char data[SIZE];
	pthread_t writer;
	int mixed = 0;

	memset(data, 'A', sizeof data);
	MUST(pwrite(fd, data, SIZE / 2, 0) == SIZE / 2);
	MUST(pwrite(fd, data, SIZE / 2, SIZE / 2) == SIZE / 2);
	MUST(pthread_barrier_init(&sync_threads, NULL, 2) == 0);
	MUST(pthread_create(&writer, NULL, publier_bloc, NULL) == 0);
	rendezvous();
	for (int i = 0; i < REPEATS; ++i) {
		MUST(pread(fd, data, sizeof data, 0) == SIZE);
		if (same(data, 'B', SIZE / 2) && same(data + SIZE / 2, 'A', SIZE / 2)) {
			mixed = 1;
			break;
		}
		if (same(data, 'B', SIZE))
			break;
		usleep(1000);
	}
	MUST(pthread_join(writer, NULL) == 0);
	MUST(pthread_barrier_destroy(&sync_threads) == 0);
	MUST(mixed);
	MUST(pread(fd, data, sizeof data, 0) == SIZE);
	MUST(same(data, 'B', SIZE));
	printf("Sans mutex de transaction: %d B puis %d A; apres commit: %d B.\n",
	       SIZE / 2, SIZE / 2, SIZE);
	MUST(close(fd) == 0);
}

int main(int argc, char **argv)
{
	if (argc > 2)
		return 2;
	if (argc == 2 && !strcmp(argv[1], "--split-demo")) {
		demontrer_fractionnement();
		return 0;
	}
	if (argc == 2)
		node = argv[1];
	standard();
	concurrence();
	puts("Tous les tests C tpbuf ont reussi.");
	return 0;
}
