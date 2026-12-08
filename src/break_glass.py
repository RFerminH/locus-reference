from evidentiary_return import get_potentia_response
from session_record import record
from shared import call_with_standby, MODEL, TEMPERATURE
from clinical_pipeline import show_formulation, show_reasoning


def run_break_glass(client, session):
    print("Break-Glass on. Potentia's response will be shown directly.")
    record(session, "human_input", "break_glass_invoked", route="direct")

    raw_evidence = input("Enter the evidence: ").strip()
    if not raw_evidence:
        print("No evidence entered. Session closed.")
        record(session,"runtime", "break_glass_closed", reason="no_evidence")
        return "cancelled"
    record(session, "human_input", "evidence_entered", text=raw_evidence)

    potentia_response = call_with_standby(get_potentia_response, raw_evidence, client)

    if potentia_response is None:
        record(session, "runtime", "potentia_response_unavailable")
        print("Potentia is unavailable. Continue with your own clinical judgment.")
        return "failed"

    record(session, "delegated_result", "potentia_response_obtained", model=MODEL, temperature=TEMPERATURE, potentia_formulation=potentia_response.potentia_formulation, rationale=potentia_response.rationale, differential=potentia_response.differential)
    show_formulation(session, potentia_response)
    show_reasoning(session, potentia_response)
    return "break_glass_return"