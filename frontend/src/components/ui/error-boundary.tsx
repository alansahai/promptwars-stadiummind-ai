"use client";

import { Component, type ReactNode } from "react";
import { Button } from "./button";

interface Props {
  children: ReactNode;
  fallbackTitle?: string;
}

interface State {
  error: Error | null;
}

/** Catches render errors in a module and shows a recoverable panel. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  render() {
    if (this.state.error) {
      return (
        <div role="alert" className="rounded-xl border border-danger/40 bg-danger/10 p-6 text-center">
          <p className="text-sm font-semibold text-danger">
            {this.props.fallbackTitle ?? "This panel failed to render"}
          </p>
          <p className="mt-1 text-xs text-slate-400">{this.state.error.message}</p>
          <Button variant="secondary" size="sm" className="mt-4" onClick={() => this.setState({ error: null })}>
            Try again
          </Button>
        </div>
      );
    }
    return this.props.children;
  }
}
