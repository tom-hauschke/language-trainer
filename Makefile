.PHONY: run test seed nightly

run:
	python3 server.py

test:
	python3 -m unittest discover -s tests -v

seed:
	python3 seed_data.py

nightly:
	python3 nightly_update.py --entries 10
