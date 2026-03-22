#!/bin/bash
set -e
host="$1"
port="$2"
shift 2
cmd="$@"

until python3 -c "import socket; s=socket.socket(); s.connect(('$host',$port)); s.close()" 2>/dev/null; do
  echo "⏳ Esperando a $host:$port..."
  sleep 2
done

echo "✅ $host:$port disponible"
exec $cmd
