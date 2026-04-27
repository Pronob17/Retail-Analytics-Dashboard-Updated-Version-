VENV = .venv/bin
.PHONY: run


run:
	$(VENV)/flask --app rad run

rundebug:
	$(VENV)/flask --app rad run --debug

