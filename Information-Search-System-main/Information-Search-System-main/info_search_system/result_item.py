from collections import defaultdict

import numpy as np


class ResultItem:
    def __init__(self,i_doc,doc_name,title,time,url,doc,score,words,terms):
        self.index = i_doc
        self.doc_name=doc_name
        self.title=title
        self.time=time
        self.url=url
        self.doc = doc
        self.score = score
        self.words=words
        self.freqs = np.zeros(len(words)) # 各个词出现的频率
        self.positions = defaultdict(list)
        self.terms=terms

    def __str__(self):
        # 类型检查
        if not isinstance(self.doc, str):
            print(f"⚠️ self.doc 类型错误: {type(self.doc)}, 值: {repr(self.doc)}")
            self.doc = str(self.doc)

        s = "\ndoc_name: " + self.doc_name + \
            "\ntitle: " + self.title + \
            "\ntime: " + self.time + \
            "\nurl: " + self.url + \
            "\nscore: " + str(self.score) + \
            "\nterms count: " + str(self.terms)
        ac = 0

        for i_word in range(len(self.words)):
            if self.freqs[i_word] < 1e-6:
                continue
            ac += 1
            s += '\n------------------------------------------------\n'
            s += '\nword: [' + self.words[i_word] + "] freq: " + str(self.freqs[i_word])

            for pos in self.positions[i_word]:  # pos 是 int
                s += f'\nposition: {pos}'
                start = max(pos - 20, 0)
                end = pos + 60
                context = self.doc[start:end].replace('\n', ' ').replace('\r', ' ')
                s += f'\n[ ...{context}... ]'

            s += '\n'

        s += '\naccuracy: ' + str(ac / len(self.words))
        return s