"""Thin client for the public Open Targets Platform GraphQL API."""
import time

import httpx

from . import config

SEARCH_Q = """
query($q:String!){search(queryString:$q, entityNames:["disease"], page:{index:0,size:8}){hits{id name description score}}}
"""

DISEASE_Q = """
query($id:String!, $n:Int!){
  disease(efoId:$id){
    id name description ancestors descendants
    drugAndClinicalCandidates{count rows{maxClinicalStage drug{id name mechanismsOfAction{rows{actionType targets{id}}}}}}
    associatedTargets(page:{index:0,size:$n}){
      count
      rows{
        score
        target{
          id approvedSymbol approvedName
          drugAndClinicalCandidates{
            count
            rows{
              maxClinicalStage
              drug{
                id name drugType maximumClinicalStage
                mechanismsOfAction{rows{mechanismOfAction actionType targets{id}}}
                indications{ rows{ disease{ id name } } }
              }
              diseases{disease{id name}}
            }
          }
        }
      }
    }
  }
}
"""


class OpenTargetsError(RuntimeError):
    pass


def _post(query: str, variables: dict, client: httpx.Client | None = None) -> dict:
    own = client is None
    client = client or httpx.Client(timeout=config.HTTP_TIMEOUT)
    last: Exception | None = None
    try:
        for attempt in range(2):  # one retry: the public API sometimes drops a request
            try:
                r = client.post(config.OPENTARGETS_URL, json={"query": query, "variables": variables})
                r.raise_for_status()
                body = r.json()
                break
            except (httpx.HTTPError, ValueError) as e:
                last = e
                time.sleep(0.6)
        else:
            raise OpenTargetsError(f"Open Targets request failed: {last}") from last
    finally:
        if own:
            client.close()
    if body.get("errors"):
        raise OpenTargetsError(body["errors"][0].get("message", "Open Targets error"))
    return body["data"]


def search_diseases(term: str, client=None) -> list[dict]:
    return _post(SEARCH_Q, {"q": term}, client)["search"]["hits"]


def get_disease_bundle(disease_id: str, n_targets: int | None = None, client=None) -> dict | None:
    data = _post(DISEASE_Q, {"id": disease_id, "n": n_targets or config.TARGETS_TO_SCAN}, client)
    return data["disease"]
