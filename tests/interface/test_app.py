from piomdf.interface.app import app_title, streamlit_command


def test_app_metadata():
    assert app_title() == "PIOMDF Interface"
    assert streamlit_command() == "streamlit run app.py"
