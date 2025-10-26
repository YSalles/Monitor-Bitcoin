import requests
import time
import os
import sys
from winotify import Notification
from PySide6 import QtWidgets, QtCore, QtGui
import threading

class IntervalSelector(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.interval_seconds = None
        self.price_threshold = None
        self.init_ui()

    def init_ui(self):
        layout = QtWidgets.QVBoxLayout()

        self.label = QtWidgets.QLabel("Escolha a opção de consulta:")
        layout.addWidget(self.label)

        self.time_checkbox = QtWidgets.QCheckBox("Tempo")
        self.value_checkbox = QtWidgets.QCheckBox("Valor")
        layout.addWidget(self.time_checkbox)
        layout.addWidget(self.value_checkbox)

        self.time_input = QtWidgets.QTimeEdit()
        self.time_input.setDisplayFormat("HH:mm:ss")
        self.time_input.setTime(QtCore.QTime(0, 0, 10))  # Valor padrão: 10 segundos
        self.time_input.setEnabled(False)
        layout.addWidget(self.time_input)

        self.value_input = QtWidgets.QLineEdit()
        self.value_input.setPlaceholderText("Digite o valor limite em USD")
        self.value_input.setEnabled(False)
        layout.addWidget(self.value_input)

        self.start_button = QtWidgets.QPushButton("Iniciar")
        self.start_button.clicked.connect(self.start_application)
        layout.addWidget(self.start_button)

        self.setLayout(layout)

        self.time_checkbox.stateChanged.connect(self.toggle_inputs)
        self.value_checkbox.stateChanged.connect(self.toggle_inputs)

        # Centralizar a janela
        self.center_window()

        # Alterar o ícone da janela
        self.setWindowIcon(QtGui.QIcon(get_icon_path()))
        self.setWindowTitle(' ')

    def toggle_inputs(self):
        if self.time_checkbox.isChecked():
            self.time_input.setEnabled(True)
            self.value_input.setEnabled(False)
            self.value_checkbox.setChecked(False)
        elif self.value_checkbox.isChecked():
            self.value_input.setEnabled(True)
            self.time_input.setEnabled(False)
            self.time_checkbox.setChecked(False)
        else:
            self.time_input.setEnabled(False)
            self.value_input.setEnabled(False)

    def start_application(self):
        if self.time_checkbox.isChecked():
            selected_time = self.time_input.time()
            hours = selected_time.hour()
            minutes = selected_time.minute()
            seconds = selected_time.second()
            self.interval_seconds = hours * 3600 + minutes * 60 + seconds
        elif self.value_checkbox.isChecked():
            try:
                self.price_threshold = float(self.value_input.text())
                self.interval_seconds = 30  # Consulta a cada 5 segundos
            except ValueError:
                QtWidgets.QMessageBox.critical(self, "Erro", "Por favor, insira um valor válido.")
                return
        self.hide()
        MainMonitor(self.interval_seconds, self.price_threshold).start_monitoring()

    def center_window(self):
        # Obter a tela onde a aplicação está sendo executada
        screen = QtWidgets.QApplication.primaryScreen()
        screen_geometry = screen.geometry()
        window_geometry = self.geometry()

        # Calcular a posição para centralizar
        x = (screen_geometry.width() - window_geometry.width()) // 2
        y = (screen_geometry.height() - window_geometry.height()) // 2
        self.move(x, y)


class MainMonitor:
    def __init__(self, interval_seconds, price_threshold):
        self.interval_seconds = interval_seconds
        self.price_threshold = price_threshold
        self.thread = threading.Thread(target=self.monitor_loop, daemon=True)
        self.tray_icon = None
        self.create_tray_icon()

    def create_tray_icon(self):
        app = QtWidgets.QApplication.instance()
        self.tray_icon = QtWidgets.QSystemTrayIcon(QtGui.QIcon(get_icon_path()), app)
        menu = QtWidgets.QMenu()

        exit_action = menu.addAction("Sair")
        exit_action.triggered.connect(self.exit_application)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.setToolTip("Monitor de Cotações")
        self.tray_icon.show()

    def exit_application(self):
        QtWidgets.QApplication.quit()

    def start_monitoring(self):
        self.thread.start()

    def monitor_loop(self):
        while True:
            rates = get_exchange_rates()
            btc_in_brl = get_btc_in_brl()
            if rates and btc_in_brl:
                if self.price_threshold is not None:
                    btc_usd = float(rates['BTCUSD']['bid'])
                    if btc_usd < self.price_threshold:
                        greeting = self.get_greeting()
                        title = f"{greeting} chefe, está na hora de comprar!\nCotações"
                        message = (
                            f"Dólar: {float(rates['USDBRL']['bid']):,.2f}\n"
                            f"Bitcoin em USD: {btc_usd:,.2f}\n"
                            f"Bitcoin em BRL: {btc_in_brl:,.2f}"
                        )
                        show_notification(title, message)
                else:
                    title = 'Cotações'
                    message = (
                        f"Dólar: {float(rates['USDBRL']['bid']):,.2f}\n"
                        f"Bitcoin em USD: {float(rates['BTCUSD']['bid']):,.2f}\n"
                        f"Bitcoin em BRL: {btc_in_brl:,.2f}"
                    )
                    show_notification(title, message)

            time.sleep(self.interval_seconds)

    def get_greeting(self):
        current_hour = QtCore.QTime.currentTime().hour()
        if 6 <= current_hour < 12:
            return "Bom dia"
        elif 12 <= current_hour < 18:
            return "Boa tarde"
        else:
            return "Boa noite"


def get_exchange_rates():
    url = "https://economia.awesomeapi.com.br/last/BTC-USD,USD-BRL"
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()
    else:
        return None


def get_btc_in_brl():
    url = "https://economia.awesomeapi.com.br/last/BTC-USD,USD-BRL"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        btc_usd = float(data['BTCUSD']['bid'])
        usd_brl = float(data['USDBRL']['bid'])
        return btc_usd * usd_brl
    else:
        return None


def get_icon_path():
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, "bitcoin.png")


def show_notification(title, message):
    notification = Notification(
        app_id="Monitor de Cotações",
        title=title,
        msg=message,
        duration='short',
        icon=get_icon_path()
    )
    notification.show()


def main():
    app = QtWidgets.QApplication(sys.argv)
    selector = IntervalSelector()
    selector.show()
    app.exec()

if __name__ == "__main__":
    main()


# pyinstaller --onefile --noconsole --icon="bitcoin.ico" --add-data "bitcoin.png;." --uac-admin bitcoin.py
