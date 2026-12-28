ifneq ($(KERNELRELEASE),)
obj-m += hello.o tpbuf.o
else
KDIR ?= /lib/modules/$(shell uname -r)/build
CC ?= gcc
CFLAGS ?= -std=gnu11 -Wall -Wextra -O2

.PHONY: all modules clean
all: modules test_tpbuf

modules:
	$(MAKE) -C "$(KDIR)" M="$(CURDIR)" modules

test_tpbuf: test_tpbuf.c tpbuf_ioctl.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -pthread $< $(LDLIBS) -o $@

clean:
	$(MAKE) -C "$(KDIR)" M="$(CURDIR)" clean
	$(RM) test_tpbuf
endif
