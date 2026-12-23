import logging
import os

from google.api_core import exceptions as google_exceptions
from google.api_core.client_options import ClientOptions
from google.cloud import discoveryengine_v1 as discoveryengine
from google.protobuf.json_format import MessageToDict


# Based on Google's Vertex AI Search sample:
# https://cloud.google.com/generative-ai-app-builder/docs/samples/genappbuilder-search
#
# Adaptations:
# - Environment-based configuration
# - Document snippet extraction
# - Input validation
# - Google Cloud API exception handling
# - Logging and user-friendly error messages

logger = logging.getLogger(__name__)


def search(
    project_id: str,
    location: str,
    engine_id: str,
    search_query: str,
) -> list[str]:
    """
    Search Betty's Bird Boutique's indexed PDF documents.

    Args:
        project_id: Google Cloud project ID.
        location: Vertex AI Search location.
        engine_id: Search application engine ID.
        search_query: Search terms or customer question.

    Returns:
        A list of relevant document snippets.

    Raises:
        google_exceptions.GoogleAPICallError:
            If the Discovery Engine API request fails.
    """

    if not search_query or not search_query.strip():
        return []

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
        query=search_query.strip(),
        page_size=10,
        content_search_spec=content_search_spec,
    )

    logger.info("Searching Betty's document datastore.")

    page_result = client.search(request=request)

    results = []

    for result in page_result:
        if not result.document:
            continue

        document = MessageToDict(
            result.document._pb,
            preserving_proto_field_name=True
        )

        derived_data = document.get("derived_struct_data", {})
        snippets = derived_data.get("snippets", [])

        for snippet in snippets:
            text = snippet.get("snippet", "").strip()

            if (
                text
                and text != "No snippet is available for this page."
            ):
                results.append(text)

    logger.info("Document search returned %d snippets.", len(results))

    return results


def search_store_documents(search_query: str) -> list[str]:
    """
    Retrieve store-specific information from Betty's PDF knowledge base.

    Use this tool for opening hours, location, history,
    founder, staff, and other documented store information.

    Args:
        search_query: Customer question or search terms.

    Returns:
        Relevant document passages or a descriptive status message.
    """

    if not search_query or not search_query.strip():
        return ["Please provide a store-related search question."]

    project_id = os.environ.get(
        "DATASTORE_PROJECT_ID",
        os.environ.get("GOOGLE_CLOUD_PROJECT", "")
    )

    engine_id = os.environ.get("DATASTORE_ENGINE_ID", "")
    location = os.environ.get("DATASTORE_LOCATION", "us")

    if not project_id or not engine_id:
        logger.error("Vertex AI Search configuration is incomplete.")
        return ["Store document search is not configured."]

    try:
        results = search(
            project_id=project_id,
            location=location,
            engine_id=engine_id,
            search_query=search_query,
        )

        if not results:
            return [
                "No relevant information was found in the store documents."
            ]

        return results

    except google_exceptions.PermissionDenied:
        logger.exception("Permission denied accessing Vertex AI Search.")
        return [
            "Store document search is temporarily unavailable "
            "because of an access permission issue."
        ]

    except google_exceptions.ResourceExhausted:
        logger.exception("Vertex AI Search quota exceeded.")
        return [
            "Store document search is temporarily unavailable "
            "because its usage limit has been reached."
        ]

    except google_exceptions.GoogleAPICallError:
        logger.exception("Vertex AI Search API request failed.")
        return [
            "Store document search is temporarily unavailable. "
            "Please try again later."
        ]

    except (ValueError, TypeError, KeyError):
        logger.exception("Failed to process document search results.")
        return [
            "Store document search encountered a processing error."
        ]