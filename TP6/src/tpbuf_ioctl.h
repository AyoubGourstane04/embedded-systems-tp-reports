/* SPDX-License-Identifier: GPL-2.0 WITH Linux-syscall-note */
#ifndef TPBUF_IOCTL_H
#define TPBUF_IOCTL_H

#include <linux/ioctl.h>

#define TPBUF_MAGIC    't'
#define TPBUF_RAZ      _IO(TPBUF_MAGIC, 0)
#define TPBUF_LONGUEUR _IOR(TPBUF_MAGIC, 1, int)

#endif
