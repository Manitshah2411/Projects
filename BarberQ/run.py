from app import create_app
import webbrowser
import threading
from app.extensions import socketio


app = create_app()

if __name__ == '__main__':
    threading.Timer(1.25, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    socketio.run(app,debug=True, host="127.0.0.1", port=5000)

