IMAGE ?= ghcr.io/moonblade/access-mgmt
TAG ?= ts_$(shell date +%s)

.PHONY: venv requirements run build push

venv:
	python3 -m venv .venv

requirements:
	.venv/bin/pip install -r source/requirements.txt

run:
	cd source && ../.venv/bin/uvicorn access_mgmt.main:app --host 0.0.0.0 --port 8000 --reload

build:
	docker build -t $(IMAGE):$(TAG) source/

push: build
	docker push $(IMAGE):$(TAG)
