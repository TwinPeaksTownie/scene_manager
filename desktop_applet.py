#!/usr/bin/env python3
"""
Tastefully Tawdry Tool Use Demo - Desktop Applet
Simple GUI launcher for the multi-agent tool demo
"""

import sys
import os
import subprocess
import time
import signal
import webbrowser
from pathlib import Path
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QTextEdit, QFrame)
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QFont, QPalette, QColor

class BattleBotsApplet(QMainWindow):
    def __init__(self):
        super().__init__()
        self.scene_pid = None
        self.claude_pid = None
        self.laura_pid = None
        self.ngrok_pid = None
        self.ngrok_url = None

        # Project directory
        self.project_dir = Path("/Users/lauras/Desktop/laura/scene_manager_repo/hf_clean")
        self.venv_python = Path("/Users/lauras/Desktop/laura/venv/bin/python")

        self.init_ui()

        # Timer to update status
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_status)
        self.status_timer.start(2000)  # Update every 2 seconds

    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Tastefully Tawdry Tool Use Demo")
        self.setGeometry(100, 100, 600, 500)

        # Dark theme
        self.set_dark_theme()

        # Main widget and layout
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout()
        main_widget.setLayout(layout)

        # Title
        title = QLabel("Tastefully Tawdry Tool Use Demo")
        title.setFont(QFont("Helvetica", 18, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Multi-Agent Orchestration with Anthropic Tools")
        subtitle.setFont(QFont("Helvetica", 12))
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #95a5a6;")
        layout.addWidget(subtitle)

        layout.addSpacing(20)

        # Control buttons
        btn_layout = QHBoxLayout()

        self.start_btn = QPushButton("▶ Start Demo")
        self.start_btn.setFont(QFont("Helvetica", 12, QFont.Bold))
        self.start_btn.setMinimumHeight(50)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                          stop:0 #667eea, stop:1 #764ba2);
                color: white;
                border-radius: 5px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                          stop:0 #7d92f5, stop:1 #8d5cb8);
            }
            QPushButton:disabled {
                background: #555;
                color: #888;
            }
        """)
        self.start_btn.clicked.connect(self.start_demo)
        btn_layout.addWidget(self.start_btn)

        self.stop_btn = QPushButton("⏹ Stop Demo")
        self.stop_btn.setFont(QFont("Helvetica", 12, QFont.Bold))
        self.stop_btn.setMinimumHeight(50)
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                          stop:0 #e74c3c, stop:1 #c0392b);
                color: white;
                border-radius: 5px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                          stop:0 #f25c4c, stop:1 #d0493b);
            }
            QPushButton:disabled {
                background: #555;
                color: #888;
            }
        """)
        self.stop_btn.clicked.connect(self.stop_demo)
        self.stop_btn.setEnabled(False)
        btn_layout.addWidget(self.stop_btn)

        layout.addLayout(btn_layout)

        layout.addSpacing(10)

        # Open browser button
        self.browser_btn = QPushButton("🌐 Open in Browser")
        self.browser_btn.setFont(QFont("Helvetica", 11))
        self.browser_btn.setMinimumHeight(40)
        self.browser_btn.setStyleSheet("""
            QPushButton {
                background: #2ecc71;
                color: white;
                border-radius: 5px;
            }
            QPushButton:hover {
                background: #3fdc81;
            }
            QPushButton:disabled {
                background: #555;
                color: #888;
            }
        """)
        self.browser_btn.clicked.connect(self.open_browser)
        self.browser_btn.setEnabled(False)
        layout.addWidget(self.browser_btn)

        layout.addSpacing(20)

        # Status section
        status_label = QLabel("Status:")
        status_label.setFont(QFont("Helvetica", 13, QFont.Bold))
        layout.addWidget(status_label)

        # Status frame
        status_frame = QFrame()
        status_frame.setStyleSheet("""
            QFrame {
                background: #2a2a2a;
                border-radius: 5px;
                padding: 10px;
            }
        """)
        status_layout = QVBoxLayout()
        status_frame.setLayout(status_layout)

        self.status_scene = QLabel("● Scene Server: Stopped")
        self.status_claude = QLabel("● Claude Agent: Stopped")
        self.status_laura = QLabel("● Laura Agent: Stopped")
        self.status_ngrok = QLabel("● ngrok: Stopped")

        for status_widget in [self.status_scene, self.status_claude,
                             self.status_laura, self.status_ngrok]:
            status_widget.setFont(QFont("Courier", 11))
            status_widget.setStyleSheet("color: #e74c3c;")
            status_layout.addWidget(status_widget)

        layout.addWidget(status_frame)

        layout.addSpacing(10)

        # URL display
        self.url_label = QLabel("URL: Not started")
        self.url_label.setFont(QFont("Courier", 10))
        self.url_label.setStyleSheet("""
            QLabel {
                background: #2a2a2a;
                color: #3498db;
                padding: 10px;
                border-radius: 5px;
            }
        """)
        self.url_label.setWordWrap(True)
        layout.addWidget(self.url_label)

        layout.addStretch()

        # Footer
        footer = QLabel("Tip: Click 'Open in Browser' once services are running")
        footer.setFont(QFont("Helvetica", 9))
        footer.setAlignment(Qt.AlignCenter)
        footer.setStyleSheet("color: #7f8c8d;")
        layout.addWidget(footer)

    def set_dark_theme(self):
        """Apply dark theme to the application"""
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(26, 26, 26))
        palette.setColor(QPalette.WindowText, QColor(255, 255, 255))
        palette.setColor(QPalette.Base, QColor(42, 42, 42))
        palette.setColor(QPalette.AlternateBase, QColor(66, 66, 66))
        palette.setColor(QPalette.Text, QColor(255, 255, 255))
        palette.setColor(QPalette.Button, QColor(53, 53, 53))
        palette.setColor(QPalette.ButtonText, QColor(255, 255, 255))
        self.setPalette(palette)

    def start_demo(self):
        """Start all demo services"""
        try:
            # Kill any existing services first
            subprocess.run(["pkill", "-f", "python.*scene_server.py"],
                         stderr=subprocess.DEVNULL)
            subprocess.run(["pkill", "-f", "python.*claude_agent.py"],
                         stderr=subprocess.DEVNULL)
            subprocess.run(["pkill", "-f", "python.*laura_agent.py"],
                         stderr=subprocess.DEVNULL)
            subprocess.run(["pkill", "-f", "ngrok"], stderr=subprocess.DEVNULL)

            time.sleep(1)

            # Create logs directory
            logs_dir = self.project_dir / "logs"
            logs_dir.mkdir(exist_ok=True)

            # Start scene_server.py
            scene_log = open(logs_dir / "scene_server.log", "w")
            scene_process = subprocess.Popen(
                [str(self.venv_python), "scene_server.py"],
                cwd=str(self.project_dir),
                stdout=scene_log,
                stderr=subprocess.STDOUT
            )
            self.scene_pid = scene_process.pid
            time.sleep(3)

            # Start claude_agent.py
            claude_log = open(logs_dir / "claude_agent.log", "w")
            claude_env = os.environ.copy()
            claude_env["CLAUDE_AGENT_PORT"] = "8001"
            claude_process = subprocess.Popen(
                [str(self.venv_python), "claude_agent.py"],
                cwd=str(self.project_dir / "agents"),
                env=claude_env,
                stdout=claude_log,
                stderr=subprocess.STDOUT
            )
            self.claude_pid = claude_process.pid
            time.sleep(1)

            # Start laura_agent.py
            laura_log = open(logs_dir / "laura_agent.log", "w")
            laura_env = os.environ.copy()
            laura_env["LAURA_AGENT_PORT"] = "8002"
            laura_process = subprocess.Popen(
                [str(self.venv_python), "laura_agent.py"],
                cwd=str(self.project_dir / "agents"),
                env=laura_env,
                stdout=laura_log,
                stderr=subprocess.STDOUT
            )
            self.laura_pid = laura_process.pid
            time.sleep(2)

            # Wait for scene server to be ready
            for _ in range(10):
                try:
                    result = subprocess.run(
                        ["curl", "-s", "http://localhost:7860/health"],
                        capture_output=True,
                        timeout=1
                    )
                    if result.returncode == 0:
                        break
                except:
                    pass
                time.sleep(1)

            # Start ngrok with config file (uses custom domain)
            ngrok_config = self.project_dir / "ngrok.yml"
            ngrok_log = open(logs_dir / "ngrok.log", "w")
            ngrok_process = subprocess.Popen(
                ["ngrok", "start", "scene-server", "--config", str(ngrok_config), "--log=stdout"],
                stdout=ngrok_log,
                stderr=subprocess.STDOUT
            )
            self.ngrok_pid = ngrok_process.pid
            time.sleep(3)

            # Set custom domain URL
            self.ngrok_url = "https://twinpeakstownie-demo.ngrok.app"
            self.url_label.setText(f"URL: {self.ngrok_url}/static/index.html")
            self.url_label.setStyleSheet("""
                QLabel {
                    background: #2a2a2a;
                    color: #2ecc71;
                    padding: 10px;
                    border-radius: 5px;
                }
            """)

            # Update button states
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.browser_btn.setEnabled(True)

            self.update_status()

        except Exception as e:
            self.url_label.setText(f"Error starting demo: {str(e)}")
            self.url_label.setStyleSheet("color: #e74c3c;")

    def stop_demo(self):
        """Stop all demo services"""
        try:
            # Kill processes
            subprocess.run(["pkill", "-f", "python.*scene_server.py"],
                         stderr=subprocess.DEVNULL)
            subprocess.run(["pkill", "-f", "python.*claude_agent.py"],
                         stderr=subprocess.DEVNULL)
            subprocess.run(["pkill", "-f", "python.*laura_agent.py"],
                         stderr=subprocess.DEVNULL)
            subprocess.run(["pkill", "-f", "ngrok"], stderr=subprocess.DEVNULL)

            # Reset PIDs
            self.scene_pid = None
            self.claude_pid = None
            self.laura_pid = None
            self.ngrok_pid = None
            self.ngrok_url = None

            # Update button states
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            self.browser_btn.setEnabled(False)

            # Update UI
            self.url_label.setText("URL: Not started")
            self.update_status()

        except Exception as e:
            self.url_label.setText(f"Error stopping demo: {str(e)}")

    def fetch_ngrok_url(self):
        """Fetch the ngrok public URL"""
        try:
            import requests
            response = requests.get("http://localhost:4040/api/tunnels")
            data = response.json()
            if data.get("tunnels"):
                self.ngrok_url = data["tunnels"][0]["public_url"]
                self.url_label.setText(f"URL: {self.ngrok_url}/static/index.html")
                self.url_label.setStyleSheet("""
                    QLabel {
                        background: #2a2a2a;
                        color: #2ecc71;
                        padding: 10px;
                        border-radius: 5px;
                    }
                """)
        except:
            self.url_label.setText("URL: Failed to fetch ngrok URL")

    def open_browser(self):
        """Open the demo in default web browser"""
        if self.ngrok_url:
            webbrowser.open(f"{self.ngrok_url}/static/index.html")
        else:
            # Fallback to local
            webbrowser.open("http://localhost:7860/static/index.html")

    def update_status(self):
        """Update service status indicators"""
        # Check scene_server
        if self.is_process_running("scene_server.py"):
            self.status_scene.setText("● Scene Server: Running")
            self.status_scene.setStyleSheet("color: #2ecc71;")
        else:
            self.status_scene.setText("● Scene Server: Stopped")
            self.status_scene.setStyleSheet("color: #e74c3c;")

        # Check claude_agent
        if self.is_process_running("claude_agent.py"):
            self.status_claude.setText("● Claude Agent: Running")
            self.status_claude.setStyleSheet("color: #2ecc71;")
        else:
            self.status_claude.setText("● Claude Agent: Stopped")
            self.status_claude.setStyleSheet("color: #e74c3c;")

        # Check laura_agent
        if self.is_process_running("laura_agent.py"):
            self.status_laura.setText("● Laura Agent: Running")
            self.status_laura.setStyleSheet("color: #2ecc71;")
        else:
            self.status_laura.setText("● Laura Agent: Stopped")
            self.status_laura.setStyleSheet("color: #e74c3c;")

        # Check ngrok
        if self.is_process_running("ngrok"):
            self.status_ngrok.setText("● ngrok: Running")
            self.status_ngrok.setStyleSheet("color: #2ecc71;")
        else:
            self.status_ngrok.setText("● ngrok: Stopped")
            self.status_ngrok.setStyleSheet("color: #e74c3c;")

    def is_process_running(self, process_name):
        """Check if a process is running"""
        try:
            result = subprocess.run(
                ["pgrep", "-f", process_name],
                capture_output=True
            )
            return result.returncode == 0
        except:
            return False

    def closeEvent(self, event):
        """Handle window close - clean up processes"""
        self.stop_demo()
        event.accept()


def main():
    app = QApplication(sys.argv)
    applet = BattleBotsApplet()
    applet.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
