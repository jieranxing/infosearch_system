import json

from config import *
import os
from sklearn.feature_extraction.text import CountVectorizer
from collections import defaultdict
from result_item import ResultItem
import numpy as np
import re

import jieba
import numpy as np
class InfoSystem:
    def __init__(self):
        self.doc_names = []
        self.text_list = []
        self.url_list = []
        self.title_list = []
        self.time_list = []

        data_folder = './data'

        for file_name in os.listdir(data_folder):
            if file_name.endswith('.json'):
                file_path = os.path.join(data_folder, file_name)
                with open(file_path, 'r', encoding='utf-8') as f:
                    js = json.load(f)
                    self.doc_names.append(file_name)
                    self.text_list.append(js['content'])
                    self.title_list.append(js['title'])
                    self.time_list.append(js['time'])
                    self.url_list.append(js['url'])

        print("Try to get the text list ...")
        print("Try to get bag ...")

        # ✅ 正确获取 bag 和 bag_fit
        self.bag, self.bag_fit = self.get_bag()  # 这里必须赋值给 self.bag_fit

        print("Try to get generate_inverse_index table...")
        self.inverse_index_table = self.generate_inverse_index()

    def get_doc_list(self):
        """
        获取文档的列表
        :return: 文档列表 []
        """
        text_list = []
        url_list = []
        title_list = []
        time_list = []
        for doc_name in self.doc_names:
            f = open(data_folder + '\\' + doc_name,'r',encoding='utf-8')
            js = json.load(f)
            text_list.append(js['content'])
            url_list.append(js['url'])
            title_list.append(js['title'])
            time_list.append(js['time'])
        return text_list,url_list,title_list,time_list

    def get_bag(self):
        """
        生成词袋模型
        :return: bag -> CountVectorizer, bag_fit -> sparse matrix
        """
        cv = CountVectorizer(
            token_pattern=r'[\u4e00-\u9fa5a-zA-Z]+'  # 支持中英文
        )
        # 注意：这里要用 self.text_list 进行 fit_transform
        cv_fit = cv.fit_transform(self.text_list)
        return cv, cv_fit  # 返回模型和矩阵

    def generate_inverse_index(self):
        """
        生成倒排索引表，每个 entry 包含 (doc_id, tf, positions)
        :return: inverse_index_table -> Dict[word] = [(doc_id, tf, [pos1, pos2, ...]), ...]
        """
        from collections import defaultdict

        inverse_index_table = defaultdict(list)

        # 获取词汇表
        if hasattr(self.bag, 'get_feature_names_out'):
            words = self.bag.get_feature_names_out()
        else:
            words = self.bag.get_feature_names()

        # 构建词汇到 id 的映射
        vocab = self.bag.vocabulary_

        # 遍历每篇文档，手动提取词频和位置（因为 CountVectorizer 不记录位置）
        for doc_id, text in enumerate(self.text_list):
            # 简单分词（可用 jieba 替代）
            tokens = list(jieba.cut(text.lower()))  # 转小写
            word_count = {}
            word_positions = {}

            for pos, word in enumerate(tokens):
                if word in vocab:  # 只保留词袋中的词
                    word_count[word] = word_count.get(word, 0) + 1
                    if word not in word_positions:
                        word_positions[word] = []
                    word_positions[word].append(pos)

            # 填入倒排表
            for word in word_count:
                word_id = vocab[word]
                if self.bag_fit[doc_id, word_id] > 0:  # 确实出现了
                    inverse_index_table[word].append((
                        doc_id,
                        word_count[word],  # 词频 tf
                        word_positions[word]  # 位置列表
                    ))

        return dict(inverse_index_table)

    def search(self, query_str):
        """
        返回查询结果
        :param query_str:查询token流
        :param inverse_index_dict:倒排索引表
        :param doc_names: 文档的名字列表
        :param text_list:文档列表
        :param cv:
        :param count_array:
        :return: list of ResultItem
        """
        inverse_index_dict=self.inverse_index_table
        doc_names=self.doc_names
        title_list=self.title_list
        url_list=self.url_list
        time_list=self.time_list
        text_list=self.text_list
        count_array=self.bag_fit
        len_docs = len(doc_names)

        word_list = np.unique(
            np.array(list(filter(None,query_str.lower().split(' '))))  # 先转为小写，再分词，再去重
        )
        print('word list: ',word_list)
        len_words = len(word_list)

        coord = np.zeros(len_docs)  # 1.评分因子 文档中匹配的词条个数/查询中所有词条的数量，越多的查询项在一个文档中，说明些文档的匹配程序越高
        for word in word_list:
            if word in inverse_index_dict:
                # print('----' + word + '----inverse index dict')
                # print(inverse_index_dict.get(word))
                for item in inverse_index_dict.get(word):  # item[0]:idx_of_text item[1]:count item[2]:position
                    coord[item[0]] = coord[item[0]] + 1
        coord = coord / len(word_list)

        terms = np.ones(len_docs)  # 文档归一化因子，文档越长该因子越小，同样匹配的文档，比较短的放比较前面。
        for i_doc in range(len_docs):
            terms[i_doc] = count_array[i_doc,].sum()
        norm = 1 / np.power(terms, 0.5)

        sigma = np.zeros(len_docs)  # 文档向量和查询向量点乘 sigma tf(word in doc) * idf(word)^2
        for word in word_list:
            doc_freq = len(inverse_index_dict.setdefault(word, list()))  # 包含该词的文档数
            idf_word = 1 + np.log(len_docs / (1 + doc_freq))  # 该词的idf值（逆文档频率）
            for item in inverse_index_dict.setdefault(word, list()):
                sigma[item[0]] = sigma[item[0]] + np.power(item[1], 0.5) * np.power(idf_word, 2)

        score = coord * sigma * norm  # 最终评定得分

        # 构造返回结果
        results_dict = dict()
        sort_i_doc = np.argsort(-score)
        for i_doc in sort_i_doc:
            if score[i_doc] > 0:
                results_dict[i_doc] = ResultItem(
                    i_doc,
                    doc_names[i_doc],
                    title_list[i_doc],
                    time_list[i_doc],
                    url_list[i_doc],
                    self.text_list[i_doc],  # ✅ 必须是字符串
                    score[i_doc],
                    word_list,
                    terms[i_doc]
                )
            else:
                break
        for i_word, word in enumerate(word_list):
            for item in inverse_index_dict.setdefault(word, list()):
                i_doc = item[0]
                results_dict[i_doc].freqs[i_word] = item[1]
                results_dict[i_doc].positions[i_word] = item[2]
        results_list = [i for i in results_dict.values()]
        results_list.sort(key=lambda x: -x.score)
        return results_list
