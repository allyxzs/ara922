.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara922 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara922 demo

grafico:
	./bin/ara922 grafico assets/grafico.svg

serve:
	./bin/ara922 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara922 grafico /tmp/ara922-grafico-check.svg
	diff assets/grafico.svg /tmp/ara922-grafico-check.svg
	./bin/ara922 demo > /dev/null

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
