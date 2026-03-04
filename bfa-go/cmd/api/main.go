package main

import (
    "bytes"
    "context"
    "encoding/json"
    "io"
    "log"
    "net/http"
    "os"
    "time"

    "github.com/google/uuid"
)

type AgentRequest struct {
    CustomerID    string                 `json:"customer_id"`
    Profile       map[string]any         `json:"profile"`
    Transactions  []map[string]any       `json:"transactions"`
}

func main() {
    addr := getEnv("BFA_ADDR", ":8080")
    agentURL := getEnv("AGENT_URL", "http://127.0.0.1:9000/v1/agent/invoke")
    apiKey := getEnv("BFA_API_KEY", "")

    mux := http.NewServeMux()

    mux.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) {
        w.WriteHeader(http.StatusOK)
        w.Write([]byte("ok"))
    })

    mux.HandleFunc("/v1/agent/invoke", func(w http.ResponseWriter, r *http.Request) {
        if r.Method != http.MethodPost {
            http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
            return
        }

        // Very simple API key (optional)
        if apiKey != "" {
            got := r.Header.Get("x-api-key")
            if got != apiKey {
                http.Error(w, "unauthorized", http.StatusUnauthorized)
                return
            }
        }

        reqID := r.Header.Get("x-request-id")
        if reqID == "" {
            reqID = uuid.New().String()
        }

        body, err := io.ReadAll(io.LimitReader(r.Body, 1<<20)) // 1MB limit
        if err != nil {
            http.Error(w, "failed to read body", http.StatusBadRequest)
            return
        }
        defer r.Body.Close()

        // Validate JSON
        var payload AgentRequest
        if err := json.Unmarshal(body, &payload); err != nil {
            http.Error(w, "invalid json", http.StatusBadRequest)
            return
        }

        ctx, cancel := context.WithTimeout(r.Context(), 25*time.Second)
        defer cancel()

        httpReq, err := http.NewRequestWithContext(ctx, http.MethodPost, agentURL, bytes.NewReader(body))
        if err != nil {
            http.Error(w, "failed to create request", http.StatusInternalServerError)
            return
        }
        httpReq.Header.Set("Content-Type", "application/json")
        httpReq.Header.Set("x-request-id", reqID)
        httpReq.Header.Set("x-customer-id", payload.CustomerID)

        // Forward auth header if needed (or set internal secret)
        if apiKey != "" {
            httpReq.Header.Set("x-api-key", apiKey)
        }

        resp, err := http.DefaultClient.Do(httpReq)
        if err != nil {
            log.Printf("agent call failed req_id=%s err=%v", reqID, err)
            http.Error(w, "agent unavailable", http.StatusBadGateway)
            return
        }
        defer resp.Body.Close()

        w.Header().Set("Content-Type", "application/json")
        w.Header().Set("x-request-id", reqID)
        w.WriteHeader(resp.StatusCode)
        io.Copy(w, resp.Body)
    })

    log.Printf("BFA running on %s -> agent %s", addr, agentURL)
    if err := http.ListenAndServe(addr, mux); err != nil {
        log.Fatal(err)
    }
}

func getEnv(k, def string) string {
    v := os.Getenv(k)
    if v == "" {
        return def
    }
    return v
}
