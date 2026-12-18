<script lang="ts">
  import clsx from "clsx";
  import SvelteMarkdown from "@humanspeak/svelte-markdown";
  import { tick } from "svelte";
  let chatListElement: HTMLElement;
  let hasNew = $state(false);

  let {
    chatHistory,
    isThinking,
    cls,
  }: {
    chatHistory: { role: "user" | "assistant"; content: string }[];
    isThinking: boolean;
    cls?: string;
  } = $props();

  function onScroll() {
    const atBottom =
      chatListElement.scrollHeight -
        chatListElement.scrollTop -
        chatListElement.clientHeight <
      40;
    if (atBottom) hasNew = false;
  }

  function scrollToBottom(behavior: ScrollBehavior = "auto") {
    chatListElement.scrollTo({
      top: chatListElement.scrollHeight,
      behavior,
    });
  }

  $effect.pre(() => {
    const last = chatHistory.at(-1);
    // Runs when either last message or isThinking change.
    last?.content;
    isThinking;

    // Before we run before the DOM updates, on the first run bind:this
    // hasn't set chatListElement yet.
    if (!chatListElement) return;

    const wasAtBottom =
      chatListElement.scrollHeight -
        chatListElement.scrollTop -
        chatListElement.clientHeight <
      40;

    // An empty assistant placeholder means I just sent: always scroll down.
    const justSent = last?.role === "assistant" && last.content === "";

    // At the bottom (or just sent): follow the stream on every chunk.
    if (wasAtBottom || justSent) {
      tick().then(() => scrollToBottom());
    } else if (last) {
      // If we are not at the bottom, show an indicator to the user
      // that a new message is streaming.
      hasNew = true;
    }
  });
</script>

<div
  class={clsx(
    "flex-1 min-h-0 overflow-y-auto p-6 space-y-4 max-w-3xl w-full mx-auto",
    cls && cls,
  )}
  bind:this={chatListElement}
  onscroll={onScroll}
>
  {#each chatHistory as msg}
    <div
      class={clsx(
        "flex",
        msg.role == "user" && "justify-end",
        msg.role != "user" && "justify-start",
      )}
    >
      <div
        class={clsx(
          "px-4 py-2 rounded-lg max-w-md whitespace-pre-wrap",
          msg.role == "user" && "bg-primary text-primary-foreground",
          msg.role != "user" &&
            "bg-surface border border-border text-foreground",
        )}
      >
        <SvelteMarkdown source={msg.content} />
      </div>
    </div>
  {/each}

  {#if isThinking}
    <div class="text-sm text-muted">thinking...</div>
  {/if}

  {#if hasNew}
    <button
      class="sticky bottom-0 mx-auto block rounded-full shadow
       bg-surface border border-border text-foreground text-sm px-3 py-1
       hover:bg-surface-muted"
      onclick={() => scrollToBottom("smooth")}
    >
      ↓ New messages
    </button>
  {/if}
</div>
