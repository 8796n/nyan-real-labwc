// SPDX-License-Identifier: MIT
// A plain Wayland window with the given app_id.
#include <QApplication>
#include <QWidget>

int main(int argc, char **argv)
{
	if (argc != 2) return 2;
	qputenv("QT_QPA_PLATFORM", "wayland");
	QApplication app(argc, argv);
	QGuiApplication::setDesktopFileName(QString::fromUtf8(argv[1]));
	QWidget window;
	window.resize(300, 200);
	window.show();
	return app.exec();
}
