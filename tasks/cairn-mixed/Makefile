DOC := report

.PHONY: all clean cleanall

all: $(DOC).pdf

$(DOC).pdf: $(DOC).tex
	tectonic $(DOC).tex

clean:
	rm -f $(DOC).aux $(DOC).log $(DOC).xdv

cleanall: clean
	rm -f $(DOC).pdf
