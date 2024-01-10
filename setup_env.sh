export PROJECT_ROOT=$(git rev-parse --show-toplevel)

deactivate

if [ -d $PROJECT_ROOT/.local_venv ]; then
    echo "Environment exists, activating"
    source $PROJECT_ROOT/.local_venv/bin/activate

    if ! cmp -s $PROJECT_ROOT/requirements.txt $PROJECT_ROOT/.local_venv/requirements_ref.txt; then
        echo "Requirements have changed, updating"
        python3 -m pip install -U pip
        python3 -m pip install -r requirements.txt
        cp $PROJECT_ROOT/requirements.txt $PROJECT_ROOT/.local_venv/requirements_ref.txt
    fi
else
    echo "Environment not found, creating fresh environment"
    python3 -m venv $PROJECT_ROOT/.local_venv
    source $PROJECT_ROOT/.local_venv/bin/activate
    python3 -m pip install -U pip
    python3 -m pip install -r requirements.txt
    cp $PROJECT_ROOT/requirements.txt $PROJECT_ROOT/.local_venv/requirements_ref.txt
fi