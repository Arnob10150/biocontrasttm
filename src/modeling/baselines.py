import numpy as np
from sklearn.feature_extraction.text import CountVectorizer


def baseline(name, text, x, tr, k, seed):
    if name == "LDA":
        from gensim.corpora import Dictionary
        from gensim.models import LdaModel

        tokens = [
            CountVectorizer(stop_words="english").build_analyzer()(s) for s in text
        ]
        vocab = Dictionary(tokens[i] for i in np.where(tr)[0])
        vocab.filter_extremes(no_below=2, no_above=1.0, keep_n=20000)
        bow = [vocab.doc2bow(t) for t in tokens]
        model = LdaModel(
            [bow[i] for i in np.where(tr)[0]],
            id2word=vocab,
            num_topics=k,
            passes=5,
            random_state=seed,
            minimum_probability=0,
        )
        z = np.array([[v for _, v in model[b]] for b in bow])
    else:
        import torch
        from contextualized_topic_models.datasets.dataset import CTMDataset
        from contextualized_topic_models.models.ctm import CombinedTM

        torch.manual_seed(seed)
        vec = CountVectorizer(max_features=2000, stop_words="english").fit(text[tr])
        bow = vec.transform(text)
        mapping = dict(enumerate(vec.get_feature_names_out()))
        model = CombinedTM(
            bow_size=len(mapping),
            contextual_size=x.shape[1],
            n_components=k,
            num_epochs=20,
            num_data_loader_workers=0,
        )
        model.fit(CTMDataset(x[tr].astype("float32"), bow[tr], mapping))
        z = model.get_doc_topic_distribution(
            CTMDataset(x.astype("float32"), bow, mapping), n_samples=5
        )
    return z.argmax(1), z
