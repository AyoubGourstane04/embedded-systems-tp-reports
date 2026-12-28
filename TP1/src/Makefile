CC = gcc
CROSS_CC = arm-linux-gnueabihf-gcc
CFLAGS = -Wall -Wextra -O2
ARCHFLAGS = -march=armv6 -mfpu=vfp -mfloat-abi=hard -marm
CIBLE ?= pi@raspberrypi.local

.PHONY: all native arm deploy clean
all: native arm
native: hello_x86 blink
arm: hello_arm blink_arm bug_arm bug_fixed_arm
%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@
hello_x86: hello.o
	$(CC) $< -o $@
blink: blink.o
	$(CC) $< -o $@
bug_arm bug_fixed_arm: CFLAGS += -g -O0
%_arm: %.c
	$(CROSS_CC) $(ARCHFLAGS) $(CFLAGS) $< -o $@
deploy: arm
	scp hello_arm blink_arm bug_arm bug_fixed_arm $(CIBLE):~/
clean:
	rm -f hello.o blink.o hello_x86 blink hello_arm blink_arm bug_arm bug_fixed_arm hello_default
