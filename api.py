

from huggingface_hub import InferenceClient



def ner(text):


    client = InferenceClient(
        provider="hf-inference",
        api_key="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"
    )

    result = client.token_classification(text,
        model="dslim/bert-base-NER-uncased",
    )
    return result
def sr(text):
    client = InferenceClient(
        provider="hf-inference",
        api_key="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"
    )
    result = client.text_classification(

        model="cardiffnlp/twitter-roberta-base-sentiment-latest",
    text=text)
    return result
def ad(text):
    client = InferenceClient(
        provider="hf-inference",
        api_key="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"
    )
    result = client.text_classification(

        model="unitary/toxic-bert",
        text=text)
    return result





