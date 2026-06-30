.PHONY: build build-cpp build-ocaml setup run demo test test-cpp test-ocaml test-python test-e2e clean

PYTHON := python3
PYTHONPATH_LOCAL := api-python:.python-packages

build: build-cpp build-ocaml

build-cpp:
	mkdir -p engine-cpp/build-direct
	g++ -std=c++17 -O2 -Wall -Wextra -Iengine-cpp/include engine-cpp/src/order_book.cpp engine-cpp/src/main.cpp -o engine-cpp/build-direct/marketlab-engine
	g++ -std=c++17 -O2 -Wall -Wextra -Iengine-cpp/include engine-cpp/src/order_book.cpp engine-cpp/tests/test_order_book.cpp -o engine-cpp/build-direct/engine-tests

build-ocaml:
	cd agents-ocaml && dune build

setup:
	$(PYTHON) -m pip install --target .python-packages -r api-python/requirements.txt

run:
	PYTHONPATH=$(PYTHONPATH_LOCAL) $(PYTHON) -m uvicorn marketlab_api.main:app --host 127.0.0.1 --port 8000

demo: build setup
	@echo "MarketLab is opening at http://127.0.0.1:8000"
	$(MAKE) run

test-cpp: build-cpp
	./engine-cpp/build-direct/engine-tests

test-ocaml:
	cd agents-ocaml && dune runtest

test-python:
	PYTHONPATH=$(PYTHONPATH_LOCAL) $(PYTHON) -m pytest api-python/tests -q

test-e2e: build
	PYTHONPATH=$(PYTHONPATH_LOCAL) $(PYTHON) -m pytest tests/test_e2e.py -q

test: test-cpp test-ocaml test-python test-e2e

clean:
	rm -rf engine-cpp/build engine-cpp/build-direct agents-ocaml/_build .venv .python-packages
