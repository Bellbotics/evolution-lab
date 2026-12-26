FROM python:3.12-slim
COPY run.py /run.py
USER 65534:65534
ENTRYPOINT ["python","-I","-S","-B","/run.py"]
