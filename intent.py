"""High-precision missing-input checks for short, self-contained commands."""
import re

_SUMMARY = re.compile(
    r"(?:summari[sz]e|give me a summary of|sum up|give me the key points (?:of|from))"
    r"(?: (?:this|it|these|the|my|the following|the attached|the above))?"
    r"(?: (?:text|article|document|notes|passage|file|email|report))?")
_EDIT = re.compile(
    r"(?:rewrite|proofread|rephrase|shorten|simplify|edit|explain|fix|debug|review)"
    r" (?:this|it|that|these|the following|the above|my|the attached)"
    r"(?: (?:code|error|function|snippet|text|email|paragraph|message|passage|document))?")
_TRANSLATE = re.compile(
    r"translate (?:this|it|that|the following|the above|these)"
    r"(?: (?:text|message|paragraph|sentence|notes))?(?: (?:into|to) [\w-]+(?: [\w-]+)?)?")
_COMPARE = re.compile(
    r"(?:compare (?:the two|these|these two|them|both)(?: (?:options|choices|plans|items|models))?"
    r"|which (?:one|of these|of the two) is better)")


def command(question):
    text = " ".join(question.casefold().split()).rstrip("?.!:")
    if len(text)>160:
        return ""
    return re.sub(r"^(?:(?:could|would|can) you )?(?:please )?", "", text)


def summary_requested(question):
    return bool(_SUMMARY.fullmatch(command(question)))


def missing_input(question):
    text = command(question)
    if _SUMMARY.fullmatch(text):
        return "Paste the text you want summarized into Reference notes or include it in the question."
    if _TRANSLATE.fullmatch(text):
        return "What text should I translate? Include the target language with the text."
    if _COMPARE.fullmatch(text):
        return "Which two options should I compare, and what matters most to you?"
    if _EDIT.fullmatch(text):
        if re.search(r"\b(?:code|debug|error|function|snippet)\b", text):
            return "Share the relevant code, the error and what you expected. Remove any credentials."
        return "Include the passage or item you want me to work on."
    return None
