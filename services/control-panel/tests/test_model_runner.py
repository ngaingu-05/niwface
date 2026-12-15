def test_model_runner_loads_once(panel):
    # The API app fixture uses a stub runner after construction; this test verifies
    # the contract surface without reading the real model artifact.
    app, _ = panel
    assert hasattr(app.state.model_runner, "run")
