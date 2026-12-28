// SPDX-License-Identifier: GPL-2.0
#include <linux/init.h>
#include <linux/kernel.h>
#include <linux/module.h>

static char *nom = "monde";
module_param(nom, charp, 0444);
MODULE_PARM_DESC(nom, "Nom a saluer");

static int __init hello_init(void)
{
	pr_info("hello: Bonjour, %s !\n", nom);
	return 0;
}

static void __exit hello_exit(void)
{
	pr_info("hello: Au revoir, %s.\n", nom);
}

module_init(hello_init);
module_exit(hello_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("TP6 - module minimal");
