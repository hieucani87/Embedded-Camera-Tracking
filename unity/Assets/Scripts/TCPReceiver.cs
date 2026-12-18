
using UnityEngine;
using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Collections.Concurrent;
using System.Globalization;

public class TCPReceiver : MonoBehaviour
{
    public UAVDashboard dashboard;

    private TcpListener server;
    private TcpClient client;
    private NetworkStream stream;
    private StreamWriter writer;
    private Thread serverThread;

    private readonly ConcurrentQueue<string> messageQueue =
        new ConcurrentQueue<string>();

    private readonly ConcurrentQueue<string> commandQueue =
        new ConcurrentQueue<string>();

    private readonly object sendLock = new object();

    private volatile bool running = false;
    private volatile bool connected = false;

    public bool IsConnected => connected;

    void Start()
    {
        running = true;

        serverThread = new Thread(StartServer);
        serverThread.IsBackground = true;
        serverThread.Start();

        Debug.Log("TCP Server starting on port 5005...");
    }

    void StartServer()
    {
        try
        {
            server = new TcpListener(IPAddress.Any, 5005);
            server.Start();

            Debug.Log("TCP Server listening on port 5005");

            while (running)
            {
                TcpClient newClient = server.AcceptTcpClient();

                client = newClient;
                connected = true;

                Debug.Log("Raspberry Pi connected!");

                try
                {
                    using (NetworkStream networkStream = newClient.GetStream())
                    using (StreamReader reader = new StreamReader(networkStream))
                    {
                        string line;

                        while (running &&
                               newClient.Connected &&
                               (line = reader.ReadLine()) != null)
                        {
                            messageQueue.Enqueue(line);
                        }
                    }
                }
                catch (Exception e)
                {
                    if (running)
                        Debug.LogWarning("TCP client error: " + e.Message);
                }

                connected = false;

                lock (sendLock)
                {
                    writer = null;
                    stream = null;
                }

                newClient.Close();
                client = null;

                messageQueue.Enqueue("DISCONNECTED");
                Debug.Log("Raspberry Pi disconnected.");
            }
        }
        catch (Exception e)
        {
            if (running)
                Debug.LogError("TCP Server error: " + e.Message);
        }
    }

    void Update()
    {
        while (messageQueue.TryDequeue(out string data))
        {
            ProcessMessage(data);
        }

        while (commandQueue.TryDequeue(out string command))
        {
            SendCommand(command);
        }
    }

    void ProcessMessage(string data)
    {
        if (data == "DISCONNECTED")
        {
            dashboard?.UpdateSystemStatus(false);
            return;
        }

        string[] values = data.Split(',');

        if (values.Length != 4)
        {
            Debug.LogWarning("Invalid TCP data: " + data);
            return;
        }

        bool detected = values[1] == "1";

        if (float.TryParse(values[2], NumberStyles.Float,
                CultureInfo.InvariantCulture, out float pan) &&
            float.TryParse(values[3], NumberStyles.Float,
                CultureInfo.InvariantCulture, out float tilt))
        {
            dashboard?.UpdateSystemStatus(true);
            dashboard?.UpdateTargetStatus(detected);
            dashboard?.UpdatePanAngle(pan);
            dashboard?.UpdateTiltAngle(tilt);
        }
    }

    public void SendCommand(string command)
    {
        lock (sendLock)
        {
            if (!connected || client == null || !client.Connected)
            {
                Debug.LogWarning("Cannot send command: Pi is not connected.");
                return;
            }

            try
            {
                NetworkStream currentStream = client.GetStream();

                byte[] bytes = Encoding.UTF8.GetBytes(command + "\n");
                currentStream.Write(bytes, 0, bytes.Length);

                Debug.Log("Sent to Pi: " + command);
            }
            catch (Exception e)
            {
                Debug.LogError("TCP send error: " + e.Message);
            }
        }
    }

    public void QueueCommand(string command)
    {
        commandQueue.Enqueue(command);
    }

    void OnApplicationQuit()
    {
        running = false;
        connected = false;

        try
        {
            client?.Close();
            server?.Stop();

            if (serverThread != null && serverThread.IsAlive)
                serverThread.Join(500);
        }
        catch (Exception e)
        {
            Debug.LogWarning(e.Message);
        }
    }
}

