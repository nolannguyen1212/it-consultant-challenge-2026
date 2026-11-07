FROM ubuntu:24.04
RUN apt-get update \
  && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3 libreoffice-writer-nogui fonts-ibm-plex \
  && rm -rf /var/lib/apt/lists/*
COPY fill.py /opt/journal/fill.py
WORKDIR /work
CMD ["sh", "-c", "python3 /opt/journal/fill.py sources/journal/template.docx 'sources/journal/AI Journal.docx' && soffice --headless --convert-to pdf --outdir . 'sources/journal/AI Journal.docx'"]
