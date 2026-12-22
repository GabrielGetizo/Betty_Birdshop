import os

from google.api_core.client_options import ClientOptions
from google.cloud import discoveryengine_v1 as discoveryengine
from google.protobuf.json_format import MessageToDict


# Based on Google's Vertex AI Search sample:
# https://cloud.google.com/generative-ai-app-builder/docs/samples/genappbuilder-search
#
# Adapted for Betty's Bird Boutique:
# - Uses environment variables
# - Retrieves document snippets
# - Provides a callable ADK tool


def search(
    project_id: str,
    location: str,
    engine_id: str,
    search_query: str,
) -> list[str]:
    """Search Betty's Bird Boutique document knowledge base."""

    client_options = (
        ClientOptions(
            api_endpoint=f"{location}-discoveryengine.googleapis.com"
        )
        if location != "global"
        else None
    )

    client = discoveryengine.SearchServiceClient(
        client_options=client_options
    )

    serving_config = (
        f"projects/{project_id}/locations/{location}"
        f"/collections/default_collection"
        f"/engines/{engine_id}"
        f"/servingConfigs/default_config"
    )

    content_search_spec = discoveryengine.SearchRequest.ContentSearchSpec(
        snippet_spec=discoveryengine.SearchRequest.ContentSearchSpec.SnippetSpec(
            return_snippet=True
        )
    )

    request = discoveryengine.SearchRequest(
        serving_config=serving_config,
        query=search_query,
        page_size=10,
        content_search_spec=content_search_spec,
    )

    page_result = client.search(request=request)

    results = []

    for result in page_result:
        document = MessageToDict(
            result.document._pb,
            preserving_proto_field_name=True
        )

        derived_data = document.get("derived_struct_data", {})
        snippets = derived_data.get("snippets", [])

        for snippet in snippets:
            text = snippet.get("snippet", "")

            if text and text != "No snippet is available for this page.":
                results.append(text)

    return results


def search_store_documents(search_query: str) -> list[str]:
    """
    Search Betty's Bird Boutique documents.

    Use this tool for questions about store hours,
    location, history, Betty, and staff information.

    Args:
        search_query: The customer's question or search terms.

    Returns:
        Relevant passages from the store's PDF documents.
    """

    project_id = os.environ.get(
        "DATASTORE_PROJECT_ID",
        os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    )

    engine_id = os.environ.get(
        "DATASTORE_ENGINE_ID",
        ""
    )

    location = os.environ.get(
        "DATASTORE_LOCATION",
        "us"
    )

    if not project_id or not engine_id:
        return ["Vertex AI Search is not configured."]

    results = search(
        project_id=project_id,
        location=location,
        engine_id=engine_id,
        search_query=search_query,
    )

    if not results:
        return ["No relevant store information was found."]

    return results