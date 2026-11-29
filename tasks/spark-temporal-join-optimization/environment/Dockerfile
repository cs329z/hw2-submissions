FROM apache/spark:4.3.0-python3

USER root
ENV SPARK_HOME=/opt/spark \
    PATH=/opt/spark/bin:$PATH \
    PYSPARK_PYTHON=python3 \
    DATA_DIR=/app/data \
    TZ=UTC

WORKDIR /app
COPY conf/spark-defaults.conf /opt/spark/conf/spark-defaults.conf
COPY bin/ /app/bin/
COPY jobs/ /app/jobs/

# Generate the input data at build time (local mode; the cluster is not up yet),
# then remove the generator so the agent only sees the data and the job.
RUN chmod +x /app/bin/*.sh \
 && mkdir -p /tmp/spark-events /app/data \
 && spark-submit --master 'local[2]' --conf spark.eventLog.enabled=false /app/jobs/generate_data.py \
 && rm -f /app/jobs/generate_data.py

# Starts master + 2 workers, then runs whatever command the harness passes.
ENTRYPOINT ["/app/bin/entrypoint.sh"]
CMD ["sleep", "infinity"]
