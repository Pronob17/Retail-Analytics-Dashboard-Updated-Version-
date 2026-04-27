VENV = .venv/bin
.PHONY: run run_debug clean


run:
	$(VENV)/flask --app rad run

run_debug:
	$(VENV)/flask --app rad run --debug

clean:
	rm -rf instance/logs/rad.log
	find . -type d -name "__pycache__" -exec rm -rf {} +

