import json
import logging
import time
from typing import List, Dict, Any

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter
from opentelemetry.instrumentation.logging import LoggingInstrumentor


# setup otel, terutama service.name
resource = Resource.create({"service.name": "dummy-rag-service"})
provider = TracerProvider(resource=resource)
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(__name__)

# idealnya ini dihubungkan dengan collector untuk dikirim ke backend OTLP
# tapi untuk demo, di-print ke terminal langsung saja
console_exporter = ConsoleSpanExporter()
provider.add_span_processor(SimpleSpanProcessor(console_exporter))

# ini metode untuk augmentasi logging python. 
# kita tidak perlu repot mengatur sendiri formatnya
LoggingInstrumentor().instrument(set_logging_format=True)
logger = logging.getLogger("dummy_rag")
logger.setLevel(logging.DEBUG)
for handler in logger.handlers:
    logger.removeHandler(handler)

# structured output
class JsonFormatter(logging.Formatter):
    def format(self, record):
        log = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
        }
        # include trace/span context
        span = trace.get_current_span()
        ctx = span.get_span_context()
        if ctx.is_valid:
            log["trace_id"] = format(ctx.trace_id, "032x")
            log["span_id"] = format(ctx.span_id, "016x")
        return json.dumps(log)
handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger.addHandler(handler)

def span_event(span, event: str, **attrs):
    span.add_event(event, attributes=attrs)
    # also mirror as structured JSON logs
    logger.info(json.dumps({"event": event,**attrs}))

# retrieval dummy
class DummyVectorStore:

    def __init__(self):
        self.docs = [
            {"id": "doc1", "text": "Jakarta mengalami penurunan tanah karena overextraction of groundwater."},
            {"id": "doc2", "text": "Solusi teknis termasuk managed aquifer recharge dan piping dari sumber permukaan."},
            {"id": "doc3", "text": "Kebijakan publik diperlukan untuk mengatur pemompaan air tanah."},
        ]

    def search(self, query: str, k: int = 3) -> List[Dict[str, Any]]:
        tokens = set(query.lower().split())
        scored = []
        for d in self.docs:
            score = sum(1 for t in tokens if t in d["text"].lower())
            scored.append((score, d))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [doc for score, doc in scored[:k]]

# LLM dummy
class DummyLLM:

    def __init__(self, model_name: str = "dummy-llm-0.1"):
        self.model_name = model_name

    def generate(self, prompt: str, max_tokens: int = 128) -> Dict[str, Any]:
        # pretend we "tokenized" the prompt
        token_count = len(prompt.split()) + 10
        # produce a simple response using the prompt
        response = f"[DUMMY GENERATION based on prompt snippet] {prompt[:200]}"
        return {
            "text": response,
            "tokens": token_count,
            "model": self.model_name,
        }


# pipeline RAG dummy
class DummyRAG:
    def __init__(self, store: DummyVectorStore, llm: DummyLLM):
        self.store = store
        self.llm = llm
        self.tracer = tracer

    def ingest(self, docs: List[Dict[str, Any]]):
        # satu span = 1 proses.
        # setiap span perlu di-set manual menggunakan context manager,
        # lalu di-set manual juga atribute (metadata) nya
        with self.tracer.start_as_current_span("ingest_documents") as span:
            span.set_attribute("component", "ingest")
            span.set_attribute("document.count", len(docs))
            span_event(span, "ingest_event", message=(f"Ingesting {len(docs)} documents"))
            time.sleep(0.01)
            span.set_attribute("ingest.status", "ok")

    def retrieve(self, query: str, k: int = 3) -> List[Dict[str, Any]]:
        # sama seperti di atas
        # satu span menyimpan keseluruhan informasi proses retrieval
        with self.tracer.start_as_current_span("retrieve_documents") as span:
            span.set_attribute("component", "retrieval")
            span.set_attribute("retrieval.query", query)
            span.set_attribute("retrieval.top_k", k)
            start = time.time()
            results = self.store.search(query, k=k)
            latency_ms = (time.time() - start) * 1000
            span.set_attribute("retrieval.latency_ms", int(latency_ms))
            span.set_attribute("retrieval.results_count", len(results))
            span_event(span, "retrieve_event", message=(f"Retrieved {len(results)} docs for query {query}"))
            return results

    def generate(self, prompt: str, retrieved: List[Dict[str, Any]]) -> Dict[str, Any]:
        # sama seperti di atas
        # kali ini kita set manual beberapa atribut
        # spesifik generation
        with self.tracer.start_as_current_span("model.generate") as span:
            span.set_attribute("component", "generation")
            span.set_attribute("gen.ai.model.name", self.llm.model_name)
            span.set_attribute("gen.ai.provider", "local-dummy")
            span.set_attribute("gen.ai.input.prompt", prompt)
            # karena RAG menggunakan dokumen hasil retrieval, kita ikutkan juga
            span.set_attribute("gen.ai.context.doc_ids", ",".join(d["id"] for d in retrieved))

            # pura-pura generate dengan LLM dummy
            start = time.time()
            out = self.llm.generate(prompt)
            latency_ms = (time.time() - start) * 1000
            # di production, ini kurang baik. Kalau terlalu panjang, 
            # sebaiknya teksnya disimpan, lalu alamatnya / referensinya saja yang dioutput
            span.set_attribute("gen.ai.output.text", out["text"])
            span.set_attribute("gen.ai.output.tokens", int(out["tokens"]))
            span.set_attribute("gen.ai.latency_ms", int(latency_ms))
            span_event(span, "generate_event", message=(f"Model generated {out['tokens']} tokens using model {out['model']}"))
            return out

    def answer(self, user_query: str) -> Dict[str, Any]:
        # span tingkat paling atas
        with self.tracer.start_as_current_span("rag.request") as span:
            span.set_attribute("component", "rag")
            span.set_attribute("rag.user_query", user_query)

            # retrieval, sederhana saja, langsung pakai query user
            retrieved = self.retrieve(user_query, k=3)

            # prompt sederhana
            prompt_parts = [f"User: {user_query}", "Context:"]
            for d in retrieved:
                prompt_parts.append(f"- {d['id']}: {d['text']}")
            prompt = "\n".join(prompt_parts)

            # generate jawaban dengan prompt berisi pertanyaan user
            # dan dokumen hasil retrieval
            gen_out = self.generate(prompt, retrieved)

            # format jadi output yang cantik
            answer = {
                "query": user_query,
                "answer": gen_out["text"],
                "sources": [d["id"] for d in retrieved],
                "llm": gen_out["model"],
            }
            span.set_attribute("rag.answer.source_count", len(answer["sources"]))
            span.set_attribute("rag.status", "ok")
            span_event(span, "final_answer_event", message=(f"RAG answered query with {len(answer['sources'])} sources"))
            return answer


if __name__ == "__main__":
    store = DummyVectorStore()
    llm = DummyLLM()
    rag = DummyRAG(store, llm)

    # pura pura ingest dokumen baru
    new_docs = [
        {"id": "doc4", "text": "Contoh dokumen tambahan tentang konservasi air."},
    ]
    rag.ingest(new_docs)

    # query
    queries = [
        "penurunan tanah jakarta solusi",
        "bagaimana mengurangi penggunaan air tanah?",
    ]

    for q in queries:
        logger.info("--- memanggil rag dengan query: %s ---", q)
        result = rag.answer(q)
        logger.info("Jawaban: %s", result["answer"])
        logger.info("Sumber: %s", result["sources"]) 

