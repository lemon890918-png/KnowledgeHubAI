#!/bin/bash
# Phoenix服务管理脚本

PHOENIX_PID_FILE="/tmp/phoenix.pid"

case "$1" in
    start)
        echo "🚀 启动Phoenix监控服务..."
        if [ -f "$PHOENIX_PID_FILE" ]; then
            PID=$(cat "$PHOENIX_PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "Phoenix服务已经在运行 (PID: $PID)"
                exit 0
            else
                rm -f "$PHOENIX_PID_FILE"
            fi
        fi
        
        python "$(dirname "$0")/start-phoenix.py" > /tmp/phoenix.log 2>&1 &
        PHOENIX_PID=$!
        echo $PHOENIX_PID > "$PHOENIX_PID_FILE"
        echo "✅ Phoenix服务已启动 (PID: $PHOENIX_PID)"
        echo "🌍 访问地址: http://localhost:6006/"
        ;;
    
    stop)
        echo "🛑 停止Phoenix监控服务..."
        if [ -f "$PHOENIX_PID_FILE" ]; then
            PID=$(cat "$PHOENIX_PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                kill "$PID"
                rm -f "$PHOENIX_PID_FILE"
                echo "✅ Phoenix服务已停止"
            else
                echo "Phoenix服务未在运行"
                rm -f "$PHOENIX_PID_FILE"
            fi
        else
            echo "未找到Phoenix服务PID文件"
        fi
        ;;
    
    status)
        if [ -f "$PHOENIX_PID_FILE" ]; then
            PID=$(cat "$PHOENIX_PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "✅ Phoenix服务正在运行 (PID: $PID)"
                echo "🌍 访问地址: http://localhost:6006/"
            else
                echo "❌ Phoenix服务PID文件存在但进程未运行"
                rm -f "$PHOENIX_PID_FILE"
            fi
        else
            echo "❌ Phoenix服务未运行"
        fi
        ;;
    
    logs)
        if [ -f "/tmp/phoenix.log" ]; then
            tail -f /tmp/phoenix.log
        else
            echo "未找到Phoenix日志文件"
        fi
        ;;
    
    *)
        echo "使用方法: $0 {start|stop|status|logs}"
        echo "  start  - 启动Phoenix服务"
        echo "  stop   - 停止Phoenix服务" 
        echo "  status - 查看服务状态"
        echo "  logs   - 查看实时日志"
        exit 1
        ;;
esac