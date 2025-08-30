src/grammar/CatenaParser.py: src/Catena.g4
	cd src && antlr4 Catena.g4 -o grammar -visitor -Dlanguage=Python3
