// SPDX-License-Identifier: GPL-2.0
#include <linux/cdev.h>
#include <linux/delay.h>
#include <linux/fs.h>
#include <linux/init.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/slab.h>
#include <linux/spinlock.h>
#include <linux/timer.h>
#include <linux/uaccess.h>

#include "tpbuf_ioctl.h"

#define NOM "tpbuf"
#define TAILLE_BUF 1024

static dev_t numero;
static struct cdev cdev_tp;
static unsigned char tampon[TAILLE_BUF];
static size_t longueur;
static DEFINE_MUTEX(verrou_io);
static DEFINE_SPINLOCK(verrou_etat);
static struct timer_list minuterie;
static unsigned long ticks;
static bool timer_enabled;
static bool split_demo;
module_param(timer_enabled, bool, 0444);
MODULE_PARM_DESC(timer_enabled, "Ajouter une ligne tick par seconde");
module_param(split_demo, bool, 0444);
MODULE_PARM_DESC(split_demo, "Démonstration: publication en deux blocs sans mutex de transaction");

static int tp_open(struct inode *inode, struct file *file)
{
	file->private_data = kmalloc(TAILLE_BUF, GFP_KERNEL);
	if (!file->private_data)
		return -ENOMEM;
	/* Le mutex des opérations sérialise aussi la réutilisation de cette zone. */
	pr_debug(NOM ": open mineur=%u\n", iminor(inode));
	return 0;
}

static int tp_release(struct inode *inode, struct file *file)
{
	kfree(file->private_data);
	return 0;
}

static ssize_t tp_read(struct file *file, char __user *dest, size_t n, loff_t *pos)
{
	unsigned char *local = file->private_data;
	unsigned long flags;
	ssize_t ret;

	if (!n)
		return 0;
	if (mutex_lock_interruptible(&verrou_io))
		return -ERESTARTSYS;

	spin_lock_irqsave(&verrou_etat, flags);
	if (*pos < 0) {
		ret = -EINVAL;
	} else if (*pos >= longueur) {
		ret = 0;
	} else {
		n = min(n, longueur - (size_t)*pos);
		memcpy(local, tampon + *pos, n);
		ret = n;
	}
	spin_unlock_irqrestore(&verrou_etat, flags);

	if (ret > 0) {
		if (copy_to_user(dest, local, n))
			ret = -EFAULT;
		else
			*pos += n;
	}
	mutex_unlock(&verrou_io);
	return ret;
}

/*
 * Variante de laboratoire. La publication de chaque moitié reste bornée et
 * protégée par le spinlock; l'opération complète cède le CPU entre les deux.
 */
static ssize_t tp_write_split_demo(const char __user *src, loff_t *pos)
{
	const size_t half = TAILLE_BUF / 2;
	unsigned long flags;
	unsigned char *local = memdup_user(src, TAILLE_BUF);

	if (IS_ERR(local))
		return PTR_ERR(local);
	spin_lock_irqsave(&verrou_etat, flags);
	memcpy(tampon, local, half);
	longueur = max(longueur, half);
	spin_unlock_irqrestore(&verrou_etat, flags);

	msleep(100);

	spin_lock_irqsave(&verrou_etat, flags);
	if (longueur < half)
		memset(tampon + longueur, 0, half - longueur);
	memcpy(tampon + half, local + half, half);
	longueur = TAILLE_BUF;
	spin_unlock_irqrestore(&verrou_etat, flags);
	kfree(local);
	WRITE_ONCE(*pos, TAILLE_BUF);
	return TAILLE_BUF;
}

static ssize_t tp_write(struct file *file, const char __user *src, size_t n,
			loff_t *pos)
{
	unsigned char *local = file->private_data;
	unsigned long flags;
	ssize_t ret;

	if (!n)
		return 0;
	if (split_demo && n == TAILLE_BUF && READ_ONCE(*pos) == 0)
		return tp_write_split_demo(src, pos);
	if (mutex_lock_interruptible(&verrou_io))
		return -ERESTARTSYS;
	if (*pos < 0) {
		ret = -EINVAL;
		goto out;
	}
	if (*pos >= TAILLE_BUF) {
		ret = -ENOSPC;
		goto out;
	}
	n = min(n, TAILLE_BUF - (size_t)*pos);
	if (copy_from_user(local, src, n)) {
		ret = -EFAULT;
		goto out;
	}

	spin_lock_irqsave(&verrou_etat, flags);
	if ((size_t)*pos > longueur)
		memset(tampon + longueur, 0, (size_t)*pos - longueur);
	memcpy(tampon + *pos, local, n);
	*pos += n;
	longueur = max(longueur, (size_t)*pos);
	spin_unlock_irqrestore(&verrou_etat, flags);
	ret = n;
out:
	mutex_unlock(&verrou_io);
	return ret;
}

static loff_t tp_llseek(struct file *file, loff_t offset, int whence)
{
	unsigned long flags;
	size_t eof;
	loff_t ret;

	if (mutex_lock_interruptible(&verrou_io))
		return -ERESTARTSYS;
	spin_lock_irqsave(&verrou_etat, flags);
	eof = longueur;
	spin_unlock_irqrestore(&verrou_etat, flags);
	ret = generic_file_llseek_size(file, offset, whence, TAILLE_BUF, eof);
	mutex_unlock(&verrou_io);
	return ret;
}

static long tp_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
	unsigned long flags;
	int n;
	long ret = 0;

	if (_IOC_TYPE(cmd) != TPBUF_MAGIC)
		return -ENOTTY;
	if (mutex_lock_interruptible(&verrou_io))
		return -ERESTARTSYS;
	switch (cmd) {
	case TPBUF_RAZ:
		spin_lock_irqsave(&verrou_etat, flags);
		longueur = 0;
		spin_unlock_irqrestore(&verrou_etat, flags);
		break;
	case TPBUF_LONGUEUR:
		spin_lock_irqsave(&verrou_etat, flags);
		n = longueur;
		spin_unlock_irqrestore(&verrou_etat, flags);
		if (put_user(n, (int __user *)arg))
			ret = -EFAULT;
		break;
	default:
		ret = -ENOTTY;
	}
	mutex_unlock(&verrou_io);
	return ret;
}

static const struct file_operations tp_fops = {
	.owner = THIS_MODULE,
	.open = tp_open,
	.release = tp_release,
	.read = tp_read,
	.write = tp_write,
	.unlocked_ioctl = tp_ioctl,
	.llseek = tp_llseek,
};

static void tp_tick(struct timer_list *timer)
{
	char ligne[32];
	size_t n;
	unsigned long flags;

	n = scnprintf(ligne, sizeof(ligne), "tick %lu\n", ++ticks);
	spin_lock_irqsave(&verrou_etat, flags);
	if (n <= TAILLE_BUF - longueur) {
		memcpy(tampon + longueur, ligne, n);
		longueur += n;
	}
	spin_unlock_irqrestore(&verrou_etat, flags);
	mod_timer(timer, jiffies + HZ);
}

static int __init tp_init(void)
{
	int err = alloc_chrdev_region(&numero, 0, 1, NOM);

	if (err)
		return err;
	cdev_init(&cdev_tp, &tp_fops);
	cdev_tp.owner = THIS_MODULE;
	err = cdev_add(&cdev_tp, numero, 1);
	if (err) {
		unregister_chrdev_region(numero, 1);
		return err;
	}
	if (timer_enabled) {
		timer_setup(&minuterie, tp_tick, 0);
		mod_timer(&minuterie, jiffies + HZ);
	}
	pr_info(NOM ": charge, majeur=%u mineur=%u minuterie=%u\n",
		MAJOR(numero), MINOR(numero), timer_enabled);
	return 0;
}

static void __exit tp_exit(void)
{
	if (timer_enabled)
		timer_shutdown_sync(&minuterie);
	cdev_del(&cdev_tp);
	unregister_chrdev_region(numero, 1);
	pr_info(NOM ": decharge\n");
}

module_init(tp_init);
module_exit(tp_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TP6 - tampon caractere de 1024 octets et minuterie");
