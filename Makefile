.PHONY: run test seed nightly

run:
	python3 server.py

test:
	python3 -m unittest discover -s tests -v
	node tests/spaced_repetition.test.js
	node tests/japanese_answers.test.js
	node tests/word_types.test.js

seed:
	python3 seed_data.py

nightly:
	python3 nightly_update.py --entries 10
