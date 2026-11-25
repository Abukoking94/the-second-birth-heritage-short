.PHONY: film radio-cut validate smoke-test force-film clean

film:
	python run_pipeline.py --mode full

radio-cut:
	python run_pipeline.py --mode radio-cut

validate:
	python pipeline/01_script.py

smoke-test:
	python pipeline/01_script.py --smoke-test

force-film:
	python run_pipeline.py --mode full --force

clean:
	python -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in [pathlib.Path('outputs/tmp')]]"
