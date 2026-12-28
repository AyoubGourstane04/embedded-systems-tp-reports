CC = gcc
CFLAGS = -std=gnu11 -Wall -Wextra -O2 -pthread
PROGRAMS = compteur_simple compteur_mutex compteur_atomic prodcons lecteurs_mutex lecteurs_rwlock chaleur chaleur_double
.PHONY: all clean
all: $(PROGRAMS)
compteur_simple compteur_mutex compteur_atomic: compteur.c common.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(MODE) $< $(LDFLAGS) $(LDLIBS) -o $@
compteur_mutex: MODE = -DUSE_MUTEX
compteur_atomic: MODE = -DUSE_ATOMIC
lecteurs_mutex lecteurs_rwlock: lecteurs.c common.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(MODE) $< $(LDFLAGS) $(LDLIBS) -o $@
lecteurs_rwlock: MODE = -DUSE_RWLOCK
chaleur chaleur_double: chaleur.c common.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(MODE) $< $(LDFLAGS) $(LDLIBS) -o $@
chaleur_double: MODE = -DDOUBLE_BARRIERE
prodcons: prodcons.c common.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $< $(LDFLAGS) $(LDLIBS) -o $@
clean:
	rm -f $(PROGRAMS)
