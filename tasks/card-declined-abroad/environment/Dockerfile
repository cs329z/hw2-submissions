FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN apt-get update && apt-get install -y --no-install-recommends sudo && rm -rf /var/lib/apt/lists/*

# The agent runs as this unprivileged user (see [agent] user in task.toml).
RUN useradd -m -s /bin/bash agent

# Simulator (bank backend + scripted customer). Root-only, so the agent can use it only through the CLIs.
COPY sim/sim_core.py sim/user_sim.py sim/bank_cli sim/user_cli /opt/cardsvc/
COPY sim/bank sim/user /usr/local/bin/
COPY sim/sudoers /etc/sudoers.d/cardsvc
RUN chmod 700 /opt/cardsvc && chmod 700 /opt/cardsvc/bank_cli /opt/cardsvc/user_cli \
 && chmod 755 /usr/local/bin/bank /usr/local/bin/user && chmod 440 /etc/sudoers.d/cardsvc \
 && python3 -c "import sys; sys.path.insert(0, '/opt/cardsvc'); import sim_core; sim_core.init_files()" \
 && chmod 700 /var/lib/cardsvc && rm -rf /opt/cardsvc/__pycache__

# Support-agent documentation
WORKDIR /app
COPY docs/policy.md docs/decline_codes.md /app/
RUN chown -R agent:agent /app
