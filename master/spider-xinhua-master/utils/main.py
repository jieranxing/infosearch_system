import sys
import os
from functools import partial
import pandas as pd
import pymysql
from PyQt5 import QtWidgets, QtCore
from PyQt5.QtChart import QChartView, QChart, QPieSeries
from PyQt5.QtCore import QUrl, QDate
from PyQt5.QtGui import QPainter
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWidgets import QTableWidgetItem
from pyecharts.charts import Pie, Bar, Grid
import pyecharts.options as opts
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from multiprocessing import Process, Manager
from sqlalchemy import NVARCHAR, VARCHAR, TEXT, DATETIME, create_engine
# ---------------------------------------------
# 路径修正：正确设置路径
# ---------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
# 清除可能错误的路径，然后添加正确路径
sys.path = [path for path in sys.path if not path.endswith(('utils/utils', 'utils/ui'))]
sys.path.insert(0, PROJECT_ROOT)  # 添加项目根目录
sys.path.insert(0, os.path.join(PROJECT_ROOT, "utils"))  # 添加utils目录
sys.path.insert(0, os.path.join(PROJECT_ROOT, "ui"))     # 添加ui目录

print("修正后的sys.path:")
for i, path in enumerate(sys.path[:5]):  # 只显示前5个路径
    print(f"{i}: {path}")
try:
    from data_thread import DataThread
    from Common import DB_STRING, IMG_PATH
    from MainUi import Ui_MainWindow
except ImportError as e:
    print(f"导入错误: {e}")
    print("检查文件是否存在:")
    print(f"data_thread.py: {os.path.exists(os.path.join(PROJECT_ROOT, 'utils', 'data_thread.py'))}")
    print(f"Common.py: {os.path.exists(os.path.join(PROJECT_ROOT, 'utils', 'Common.py'))}")
    print(f"MainUi.py: {os.path.exists(os.path.join(PROJECT_ROOT, 'ui', 'MainUi.py'))}")
    sys.exit(1)
def crawl(Q):
    process = CrawlerProcess(get_project_settings())
    process.crawl('news', Q=Q)
    process.start()
class MainWin(Ui_MainWindow, QtWidgets.QMainWindow):
    def __init__(self):
        super(Ui_MainWindow, self).__init__()
        self.browser_map = None
        self.setupUi(self)
        self.initUi()
        self.p = None
        pymysql.install_as_MySQLdb()
        self.conn = create_engine(DB_STRING)
        self.dtype_dict = {
            "contentId": NVARCHAR(length=255),
            "title": VARCHAR(length=255),
            "url": NVARCHAR(length=255),
            "content": TEXT,
            "date": DATETIME,
            "publish": NVARCHAR(length=32),
            "editor": VARCHAR(length=32),
        }
        # 事件绑定
        self.btn_start.clicked.connect(self.start_crawl)
        self.btn_create.clicked.connect(self.table_create)
        self.btn_delete.clicked.connect(self.table_delete)
        self.btn_save.clicked.connect(self.table_save)
        self.btn_search_data.clicked.connect(self.search_data)

        self.Q = Manager().Queue()
        self.data_thread = DataThread(self)
        self.progress_bar.setValue(1)

        self.search_data()

    def search_data(self):
        try:
            start_date = self.start_date.date().toString("yyyy-MM-dd")
            end_date = self.end_date.date().toString("yyyy-MM-dd")

            sql = f"select * from news where `date` > '{start_date}' and `date` < '{end_date}'"
            df = pd.read_sql(sql, con=self.conn)
            if df.empty:
                return

            word_items = self.data_thread.get_word_items(df)
            x = [i[0] for i in word_items[:15]]
            y = [i[1] for i in word_items[:15]]

            pie = (
                Pie()
                .add("", word_items[:15], center=["35%", "50%"])
                .set_global_opts(legend_opts=opts.LegendOpts(pos_left="15%"))
                .set_series_opts(label_opts=opts.LabelOpts(formatter="{b}: {c}"))
            )

            bar = (
                Bar()
                .add_xaxis(x)
                .add_yaxis("关键词", y)
                .set_global_opts(
                    title_opts=opts.TitleOpts(title="词频可视化分析", subtitle=""),
                    legend_opts=opts.LegendOpts(is_show=False),
                )
            )

            grid = Grid(init_opts=opts.InitOpts(width="1200px", height="500px"))
            grid.add(bar, opts.global_options.GridOpts(pos_left="65%"))
            grid.add(pie, opts.global_options.GridOpts(pos_right="60%"))
            html_path = os.path.join(IMG_PATH, "search_data.html")
            grid.render(html_path)

            wrapper1 = partial(self.search_data_map.load, QUrl(f'file:///{html_path}'))
            QtCore.QTimer.singleShot(0, wrapper1)

        except Exception as e:
            print("search_data error:", e)

    def table_delete(self):
        while self.news_table_widget.selectedIndexes():
            rowIdx = self.news_table_widget.selectedIndexes()[0]
            self.news_table_widget.removeRow(rowIdx.row())

    def table_save(self):
        if self.data_thread.spider_status == 1:
            num_rows = self.news_table_widget.rowCount()
            num_cols = self.news_table_widget.columnCount()
            if num_rows <= 0:
                return
            tmp_df = pd.DataFrame(
                columns=['title', 'date', "url", "publish", "editor", "content", "contentId"], index=range(num_rows)
            )
            for i in range(num_rows):
                for j in range(num_cols):
                    item = self.news_table_widget.item(i, j)
                    tmp_df.iloc[i, j] = item.text() if item else ""
            tmp_df.dropna(axis=0, how='any', inplace=True)
            tmp_df.to_sql('news', con=self.conn, chunksize=10000, if_exists="replace", index=False,
                          dtype=self.dtype_dict)

    def table_create(self):
        if self.data_thread.spider_status == 1:
            row = self.news_table_widget.rowCount()
            self.news_table_widget.insertRow(row)
            for col in range(7):
                self.news_table_widget.setItem(row, col, QTableWidgetItem(" "))
            self.news_table_widget.scrollTo(self.news_table_widget.model().index(row, 0))

    def initUi(self):
        self.browser_map = QWebEngineView()
        self.word_pie_map = QWebEngineView()
        self.search_data_map = QWebEngineView()

        widths = [200, 200, 400, 100, 100, 300, 100]
        for i, w in enumerate(widths):
            self.news_table_widget.setColumnWidth(i, w)

        self.start_date.setDate(QDate.currentDate().addDays(-15))
        self.end_date.setDate(QDate.currentDate())

        # 初始化图表
        cate = ["编辑人"]
        data = [1]
        pie = (
            Pie()
            .add("", [list(z) for z in zip(cate, data)], label_opts=opts.LabelOpts(position="outside", formatter="{d}%"))
            .set_global_opts(
                title_opts=opts.TitleOpts(title="编辑人", pos_left='50%'),
                legend_opts=opts.LegendOpts(type_="scroll", pos_top="20%", pos_left="80%", orient="vertical"),
            )
        )
        html_path = os.path.join(IMG_PATH, "editor_pie.html")
        pie.render(html_path)
        self.browser_map.load(QUrl(f'file:///{html_path}'))

        series = QPieSeries()
        self.chart = QChart()
        self.chart.legend().hide()
        self.chart.addSeries(series)
        self.chart.setTitle("编辑人")

        chartview = QChartView(self.chart)
        chartview.setRenderHint(QPainter.Antialiasing)

        self.chart.removeAllSeries()

        self.layout_word_pie.addWidget(self.word_pie_map)
        self.layout_editor_pie.addWidget(chartview)
        self.layout_search.addWidget(self.search_data_map)

    def start_crawl(self):
        if self.btn_start.text() == '开始爬取':
            self.btn_start.setText('停止爬取')
            if not self.p:
                self.p = Process(target=crawl, args=(self.Q,))
                self.p.start()
                self.data_thread.start()
                self.data_thread.start_status = 1
                self.news_table_widget.setRowCount(0)
                self.news_table_widget.clearContents()
            else:
                self.data_thread.start_status = 1
        else:
            self.btn_start.setText('开始爬取')
            self.data_thread.start_status = 0


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = MainWin()
    ui.show()
    sys.exit(app.exec_())
