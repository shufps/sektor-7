.PHONY: all rom
all:
	mkdir -p data
	python3 bake.py
	$(MAKE) rom
rom:
	ca65 blackout.s -o data/game.o
	ld65 -C cart.cfg data/game.o -o blackout.nes -m data/game.map -Ln data/labels.txt
