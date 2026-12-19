
// VoxEval AI - Persistent conversation state management hook

"use client"; // Enable client-side React state and lifecycle management

import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react"; // Import the required React hooks

import {
  createConversation as apiCreateConversation,
  listConversations as apiListConversations,
  getConversation as apiGetConversation,
  renameConversation as apiRenameConversation,
  deleteConversation as apiDeleteConversation,
} from "../lib/api/conversations.ts"; // Import the validated persistent API operations

import type {
  ConversationCreateRequest,
  PersistentConversation,
} from "../types/conversation-api.ts"; // Import persistent conversation API contracts

import type {
  PersistentConversationOptions,
  PersistentConversationController,
  PersistentConversationState,
  ConversationMutation,
} from "../types/persistent-conversation.ts"; // Import frontend state management contracts

import {
  normalizePageSize,
  createInitialConversationState,
  mergeConversationPages,
  upsertConversation,
  removeConversation,
  normalizeConversationError,
  isCancelledConversationError,
  isCurrentRequest,
  calculateNextOffset,
  hasAdditionalPage,
} from "../lib/persistentConversationState.ts"; // Import reusable state management utilities

export function usePersistentConversation(
  options: PersistentConversationOptions = {},
): PersistentConversationController {

  const pageSize =
    normalizePageSize(options.pageSize); // Validate the configured pagination size

  const autoLoad =
    options.autoLoad ?? true; // Enable automatic initial loading by default

  const [state, setState] =
    useState<PersistentConversationState>(
      createInitialConversationState,
    ); // Initialize the renderable conversation state

  const stateRef =
    useRef(state); // Maintain the latest state for asynchronous operations

  const mountedRef =
    useRef(false); // Track whether the hook lifecycle is active

  const listControllerRef =
    useRef<AbortController | null>(null); // Track the current conversation listing request

  const detailControllerRef =
    useRef<AbortController | null>(null); // Track the current conversation detail request

  const listRequestIdRef =
    useRef(0); // Track the latest listing request identifier

  const detailRequestIdRef =
    useRef(0); // Track the latest detail request identifier

  const mutationLockRef =
    useRef(false); // Prevent overlapping conversation mutations

  const updateState = useCallback(
    (
      updater: (
        previous: PersistentConversationState,
      ) => PersistentConversationState,
    ): void => {

      if (!mountedRef.current) {
        return; // Prevent state updates after lifecycle cleanup
      }

      const nextState =
        updater(stateRef.current); // Calculate the next state from the latest synchronous snapshot

      stateRef.current =
        nextState; // Immediately synchronize the reference

      setState(
        nextState,
      ); // Schedule the React component update
    },
    [],
  );

  const cancelListRequest = useCallback(
    (): void => {

      listRequestIdRef.current +=
        1; // Invalidate any previous listing response

      listControllerRef.current?.abort(); // Cancel the current listing request

      listControllerRef.current =
        null; // Release the listing request controller
    },
    [],
  );

  const cancelDetailRequest = useCallback(
    (): void => {

      detailRequestIdRef.current +=
        1; // Invalidate any previous detail response

      detailControllerRef.current?.abort(); // Cancel the current detail request

      detailControllerRef.current =
        null; // Release the detail request controller
    },
    [],
  );

  const fetchConversationPage = useCallback(
    async (
      append: boolean,
      allowDuringMutation = false,
    ): Promise<void> => {

      if (!mountedRef.current) {
        return; // Ignore operations outside the active lifecycle
      }

      if (
        mutationLockRef.current &&
        !allowDuringMutation
      ) {
        return; // Prevent external list requests during a mutation
      }

      const current =
        stateRef.current; // Retrieve the latest state snapshot

      if (
        append &&
        (
          !current.hasMore ||
          current.isLoadingMore ||
          current.listStatus === "loading" ||
          listControllerRef.current !== null
        )
      ) {
        return; // Prevent duplicate or unnecessary pagination requests
      }

      cancelListRequest(); // Invalidate and cancel obsolete listing requests

      const controller =
        new AbortController(); // Create a controller for the new listing request

      listControllerRef.current =
        controller; // Register the active listing controller

      const requestId =
        ++listRequestIdRef.current; // Generate the current listing request identifier

      const offset =
        append ? current.nextOffset : 0; // Select the next page or restart from the first page

      updateState((previous) => ({
        ...previous,

        listStatus:
          append
            ? previous.listStatus
            : "loading", // Track first-page loading separately from pagination

        isLoadingMore:
          append, // Identify additional page retrieval

        listError:
          null, // Clear previous listing errors
      }));

      try {
        const response =
          await apiListConversations(
            {
              limit: pageSize,
              offset,
            },
            {
              signal: controller.signal,
            },
          ); // Retrieve a validated conversation page

        if (
          !mountedRef.current ||
          !isCurrentRequest(
            requestId,
            listRequestIdRef.current,
            controller.signal,
          )
        ) {
          return; // Discard cancelled or obsolete listing responses
        }

        updateState((previous) => ({
          ...previous,

          conversations:
            append
              ? mergeConversationPages(
                  previous.conversations,
                  response.conversations,
                )
              : response.conversations, // Merge additional pages or replace the first page

          listStatus:
            "success", // Record successful conversation retrieval

          listError:
            null, // Clear previous listing failures

          isLoadingMore:
            false, // Complete pagination activity

          nextOffset:
            calculateNextOffset(
              offset,
              response.count,
            ), // Calculate the next backend offset

          hasMore:
            hasAdditionalPage(
              response.count,
              pageSize,
            ), // Determine whether another page may exist
        }));

      } catch (error: unknown) {

        if (
          !mountedRef.current ||
          !isCurrentRequest(
            requestId,
            listRequestIdRef.current,
            controller.signal,
          ) ||
          isCancelledConversationError(error)
        ) {
          return; // Ignore obsolete or intentionally cancelled requests
        }

        updateState((previous) => ({
          ...previous,

          listStatus:
            append
              ? previous.listStatus
              : "error", // Preserve the existing listing status after pagination failure

          listError:
            normalizeConversationError(error), // Store the normalized listing failure

          isLoadingMore:
            false, // Complete the failed pagination operation
        }));

      } finally {

        if (
          listControllerRef.current === controller
        ) {
          listControllerRef.current =
            null; // Release only the controller belonging to this request
        }
      }
    },
    [
      pageSize,
      cancelListRequest,
      updateState,
    ],
  );

  const refreshConversations = useCallback(
    async (): Promise<void> => {

      await fetchConversationPage(
        false,
      ); // Reload the first conversation page
    },
    [fetchConversationPage],
  );

  const loadMoreConversations = useCallback(
    async (): Promise<void> => {

      await fetchConversationPage(
        true,
      ); // Retrieve the next conversation page
    },
    [fetchConversationPage],
  );

  const fetchConversationDetail = useCallback(
    async (
      conversationId: string,
      allowDuringMutation = false,
    ): Promise<void> => {

      if (!mountedRef.current) {
        return; // Ignore requests outside the active lifecycle
      }

      if (
        mutationLockRef.current &&
        !allowDuringMutation
      ) {
        return; // Prevent conflicting detail requests during a mutation
      }

      cancelDetailRequest(); // Cancel and invalidate the previous detail request

      const controller =
        new AbortController(); // Create the new detail request controller

      detailControllerRef.current =
        controller; // Register the active detail request

      const requestId =
        ++detailRequestIdRef.current; // Generate the current detail request identifier

      updateState((previous) => ({
        ...previous,

        activeConversationId:
          conversationId, // Immediately identify the newly selected conversation

        activeConversation:
          previous.activeConversationId === conversationId
            ? previous.activeConversation
            : null, // Preserve existing details only when refreshing the same conversation

        detailStatus:
          "loading", // Track the active detail request

        detailError:
          null, // Clear previous detail errors
      }));

      try {
        const response =
          await apiGetConversation(
            conversationId,
            {
              signal: controller.signal,
            },
          ); // Retrieve the validated persistent conversation and messages

        if (
          !mountedRef.current ||
          !isCurrentRequest(
            requestId,
            detailRequestIdRef.current,
            controller.signal,
          ) ||
          stateRef.current.activeConversationId !== conversationId
        ) {
          return; // Reject responses belonging to obsolete conversation selections
        }

        updateState((previous) => ({
          ...previous,

          activeConversation:
            response, // Store the selected conversation and its message history

          detailStatus:
            "success", // Record successful detail retrieval

          detailError:
            null, // Clear previous detail failures
        }));

      } catch (error: unknown) {

        if (
          !mountedRef.current ||
          !isCurrentRequest(
            requestId,
            detailRequestIdRef.current,
            controller.signal,
          ) ||
          isCancelledConversationError(error)
        ) {
          return; // Ignore obsolete or intentionally cancelled detail requests
        }

        const normalizedError =
          normalizeConversationError(error); // Normalize the conversation detail failure

        updateState((previous) => ({
          ...previous,

          activeConversation:
            normalizedError.status === 404
              ? null
              : previous.activeConversation, // Clear missing conversations but preserve cached details for other failures

          detailStatus:
            "error", // Record unsuccessful detail retrieval

          detailError:
            normalizedError, // Store the normalized detail error
        }));

      } finally {

        if (
          detailControllerRef.current === controller
        ) {
          detailControllerRef.current =
            null; // Release only the controller belonging to this request
        }
      }
    },
    [
      cancelDetailRequest,
      updateState,
    ],
  );

  const selectConversation = useCallback(
    async (
      conversationId: string,
    ): Promise<void> => {

      await fetchConversationDetail(
        conversationId,
      ); // Retrieve the requested persistent conversation
    },
    [fetchConversationDetail],
  );

  const refreshActiveConversation = useCallback(
    async (): Promise<void> => {

      const conversationId =
        stateRef.current.activeConversationId; // Retrieve the current selection

      if (conversationId === null) {
        return; // Avoid requesting details without an active conversation
      }

      await fetchConversationDetail(
        conversationId,
      ); // Refresh the selected conversation and its messages
    },
    [fetchConversationDetail],
  );

  const clearSelection = useCallback(
    (): void => {

      if (mutationLockRef.current) {
        return; // Prevent selection changes during an active mutation
      }

      cancelDetailRequest(); // Cancel obsolete conversation detail retrieval

      updateState((previous) => ({
        ...previous,

        activeConversationId:
          null, // Clear the selected conversation identifier

        activeConversation:
          null, // Clear the selected conversation details

        detailStatus:
          "idle", // Reset the detail loading status

        detailError:
          null, // Clear previous detail errors
      }));
    },
    [
      cancelDetailRequest,
      updateState,
    ],
  );

  const beginMutation = useCallback(
    (
      operation: Exclude<ConversationMutation, null>,
    ): boolean => {

      if (
        !mountedRef.current ||
        mutationLockRef.current
      ) {
        return false; // Reject overlapping mutations synchronously
      }

      mutationLockRef.current =
        true; // Acquire the mutation lock before asynchronous execution

      cancelListRequest(); // Prevent stale listing responses from overwriting mutation results

      cancelDetailRequest(); // Prevent stale detail responses from overwriting mutation results

      updateState((previous) => ({
        ...previous,

        mutation:
          operation, // Identify the active mutation

        mutationError:
          null, // Clear previous mutation failures

        isLoadingMore:
          false, // Reset cancelled pagination activity

        listStatus:
          previous.listStatus === "loading"
            ? "idle"
            : previous.listStatus, // Reset an interrupted listing request

        detailStatus:
          previous.detailStatus === "loading"
            ? previous.activeConversation
              ? "success"
              : "idle"
            : previous.detailStatus, // Reset an interrupted detail request
      }));

      return true; // Confirm successful mutation lock acquisition
    },
    [
      cancelListRequest,
      cancelDetailRequest,
      updateState,
    ],
  );

  const finishMutation = useCallback(
    (): void => {

      mutationLockRef.current =
        false; // Release the synchronous mutation lock

      updateState((previous) => ({
        ...previous,

        mutation:
          null, // Clear the active mutation indicator
      }));
    },
    [updateState],
  );

  const reconcileAfterMutation = useCallback(
    async (): Promise<void> => {

      if (!mountedRef.current) {
        return; // Avoid reconciliation after lifecycle cleanup
      }

      const activeId =
        stateRef.current.activeConversationId; // Capture the current conversation selection

      await Promise.all([
        fetchConversationPage(
          false,
          true,
        ), // Reload the first page to restore authoritative pagination

        activeId
          ? fetchConversationDetail(
              activeId,
              true,
            )
          : Promise.resolve(), // Refresh the selected conversation when one exists
      ]);
    },
    [
      fetchConversationPage,
      fetchConversationDetail,
    ],
  );

  const createConversation = useCallback(
    async (
      request: ConversationCreateRequest = {},
    ): Promise<PersistentConversation | null> => {

      if (!beginMutation("create")) {
        return null; // Reject a duplicate or overlapping creation operation
      }

      try {
        const created =
          await apiCreateConversation(
            request,
          ); // Create a persistent conversation through FastAPI

        if (mountedRef.current) {

          updateState((previous) => ({
            ...previous,

            conversations:
              upsertConversation(
                previous.conversations,
                created,
              ), // Immediately include the newly created conversation

            activeConversationId:
              created.id, // Select the backend-generated conversation identifier

            activeConversation:
              {
                ...created,
                messages: [],
              }, // Initialize the newly created conversation with empty history

            detailStatus:
              "success", // Record the available new conversation details

            detailError:
              null, // Clear previous detail errors

            hasMore:
              false, // Temporarily disable pagination until reconciliation
          }));

          await reconcileAfterMutation(); // Synchronize the listing and selected conversation with the backend
        }

        return created; // Return the successfully created persistent conversation

      } catch (error: unknown) {

        updateState((previous) => ({
          ...previous,

          mutationError:
            normalizeConversationError(error), // Store the creation failure
        }));

        await reconcileAfterMutation(); // Reconcile state after a potentially ambiguous mutation failure

        return null; // Indicate unsuccessful or unconfirmed creation

      } finally {

        finishMutation(); // Always release the mutation lock
      }
    },
    [
      beginMutation,
      finishMutation,
      reconcileAfterMutation,
      updateState,
    ],
  );

  const renameConversation = useCallback(
    async (
      conversationId: string,
      title: string,
    ): Promise<PersistentConversation | null> => {

      if (!beginMutation("rename")) {
        return null; // Reject overlapping mutation operations
      }

      try {
        const renamed =
          await apiRenameConversation(
            conversationId,
            { title },
          ); // Persist the validated replacement title

        updateState((previous) => ({
          ...previous,

          conversations:
            upsertConversation(
              previous.conversations,
              renamed,
            ), // Update the conversation listing

          activeConversation:
            previous.activeConversation?.id === renamed.id
              ? {
                  ...previous.activeConversation,
                  ...renamed,
                }
              : previous.activeConversation, // Update active metadata without discarding stored messages

          hasMore:
            false, // Temporarily disable pagination until reconciliation
        }));

        await reconcileAfterMutation(); // Reload authoritative backend state

        return renamed; // Return the updated persistent conversation

      } catch (error: unknown) {

        updateState((previous) => ({
          ...previous,

          mutationError:
            normalizeConversationError(error), // Store the rename failure
        }));

        await reconcileAfterMutation(); // Reconcile after an unsuccessful or ambiguous update

        return null; // Indicate unsuccessful or unconfirmed renaming

      } finally {

        finishMutation(); // Always release the mutation lock
      }
    },
    [
      beginMutation,
      finishMutation,
      reconcileAfterMutation,
      updateState,
    ],
  );

  const deleteConversation = useCallback(
    async (
      conversationId: string,
    ): Promise<boolean> => {

      if (!beginMutation("delete")) {
        return false; // Reject overlapping deletion operations
      }

      try {
        await apiDeleteConversation(
          conversationId,
        ); // Delete the requested persistent conversation

        updateState((previous) => {

          const deletingActive =
            previous.activeConversationId === conversationId; // Determine whether the selected conversation was deleted

          return {
            ...previous,

            conversations:
              removeConversation(
                previous.conversations,
                conversationId,
              ), // Remove the deleted conversation from the listing

            activeConversationId:
              deletingActive
                ? null
                : previous.activeConversationId, // Clear the selection only when deleting the active conversation

            activeConversation:
              deletingActive
                ? null
                : previous.activeConversation, // Preserve unrelated conversation details

            detailStatus:
              deletingActive
                ? "idle"
                : previous.detailStatus, // Reset the deleted conversation detail status

            detailError:
              deletingActive
                ? null
                : previous.detailError, // Clear errors associated with the deleted selection

            hasMore:
              false, // Temporarily disable pagination until reconciliation
          };
        });

        await reconcileAfterMutation(); // Synchronize the listing and remaining selection

        return true; // Confirm successful backend deletion

      } catch (error: unknown) {

        updateState((previous) => ({
          ...previous,

          mutationError:
            normalizeConversationError(error), // Store the deletion failure
        }));

        await reconcileAfterMutation(); // Reconcile after an unsuccessful or ambiguous deletion

        return false; // Indicate unsuccessful or unconfirmed deletion

      } finally {

        finishMutation(); // Always release the mutation lock
      }
    },
    [
      beginMutation,
      finishMutation,
      reconcileAfterMutation,
      updateState,
    ],
  );

  const clearErrors = useCallback(
    (): void => {

      updateState((previous) => ({
        ...previous,

        listError:
          null, // Clear conversation listing errors

        detailError:
          null, // Clear conversation detail errors

        mutationError:
          null, // Clear conversation mutation errors
      }));
    },
    [updateState],
  );

  useEffect(() => {

    mountedRef.current =
      true; // Activate the hook lifecycle

    if (autoLoad) {
      void refreshConversations(); // Automatically retrieve the first conversation page
    }

    return () => {

      mountedRef.current =
        false; // Prevent state updates after lifecycle cleanup

      cancelListRequest(); // Cancel outstanding conversation listing requests

      cancelDetailRequest(); // Cancel outstanding conversation detail requests

      // Do not cancel persistent mutations because the backend may already have committed them
    };

  }, [
    autoLoad,
    refreshConversations,
    cancelListRequest,
    cancelDetailRequest,
  ]);

  return {
    ...state, // Expose the complete persistent conversation state

    isMutating:
      state.mutation !== null, // Expose a convenient mutation activity indicator

    refreshConversations, // Expose first-page refresh

    loadMoreConversations, // Expose additional page retrieval

    selectConversation, // Expose persistent conversation selection

    refreshActiveConversation, // Expose selected conversation refresh

    clearSelection, // Expose selection reset

    createConversation, // Expose persistent conversation creation

    renameConversation, // Expose persistent conversation renaming

    deleteConversation, // Expose persistent conversation deletion

    clearErrors, // Expose application error clearing
  };
}
