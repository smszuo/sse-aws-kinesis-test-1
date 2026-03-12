# Lambda cusume Kinesis
Status: Done

# trascript format
```json
{
    "Records": [
        {
            "kinesis": {
                "kinesisSchemaVersion": "1.0",
                "partitionKey": "ed821202-8807-4c3c-b19f-c8fc17d0c6bd",
                "sequenceNumber": "49672325321884874900553012042017966329016375563807358978",
                "data": "eyJWZXJzaW9uIjoiMS4wLjAiLCJDaGFubmVsIjoiVk9JQ0UiLCJBY2NvdW50SWQiOiI4OTE4MzEzMjUxMDUiLCJJbnN0YW5jZUlkIjoiZThiYmExMDgtYjYwMy00MzE3LWI5YmYtOTNiZjk1ZjA5NjM4IiwiQ29udGFjdElkIjoiZWQ4MjEyMDItODgwNy00YzNjLWIxOWYtYzhmYzE3ZDBjNmJkIiwiTGFuZ3VhZ2VDb2RlIjoiZW4tVVMiLCJFdmVudFR5cGUiOiJTRUdNRU5UUyIsIlNlZ21lbnRzIjpbeyJVdHRlcmFuY2UiOnsiUGFydGljaXBhbnRJZCI6IkFHRU5UIiwiUGFydGljaXBhbnRSb2xlIjoiQUdFTlQiLCJCZWdpbk9mZnNldE1pbGxpcyI6NDcwNywiRW5kT2Zmc2V0TWlsbGlzIjo1ODE3LCJJZCI6IjkwNTZmNTNiLTAxOWMtNDdmYy05MDkxLTgwMGY0YWY2MGIzNCIsIlRyYW5zY3JpcHRJZCI6ImEwZDNkOTdhLWIyYWEtNDM2NC05ODk4LWVjNWY0MmJiNGUxMCIsIlBhcnRpYWxDb250ZW50Ijoid2luZG93IGlzIG5vdC4iLCJUaW1lIjp7IkFic29sdXRlVGltZSI6IjIwMjYtMDMtMDVUMDM6MzQ6NTAuMjk5WiJ9fX1dfQ==",
                "approximateArrivalTimestamp": 1772681692.083
            },
            "eventSource": "aws:kinesis",
            "eventVersion": "1.0",
            "eventID": "shardId-000000000000:49672325321884874900553012042017966329016375563807358978",
            "eventName": "aws:kinesis:record",
            "invokeIdentityArn": "arn:aws:iam::891831325105:role/service-role/v2-connect-lambda-role",
            "awsRegion": "us-east-1",
            "eventSourceARN": "arn:aws:kinesis:us-east-1:891831325105:stream/connect-contact-lens-realtime"
        },
        {
            "kinesis": {
                "kinesisSchemaVersion": "1.0",
                "partitionKey": "ed821202-8807-4c3c-b19f-c8fc17d0c6bd",
                "sequenceNumber": "49672325321884874900553012042075994768357877832912732162",
                "data": "eyJWZXJzaW9uIjoiMS4wLjAiLCJDaGFubmVsIjoiVk9JQ0UiLCJBY2NvdW50SWQiOiI4OTE4MzEzMjUxMDUiLCJJbnN0YW5jZUlkIjoiZThiYmExMDgtYjYwMy00MzE3LWI5YmYtOTNiZjk1ZjA5NjM4IiwiQ29udGFjdElkIjoiZWQ4MjEyMDItODgwNy00YzNjLWIxOWYtYzhmYzE3ZDBjNmJkIiwiTGFuZ3VhZ2VDb2RlIjoiZW4tVVMiLCJFdmVudFR5cGUiOiJTRUdNRU5UUyIsIlNlZ21lbnRzIjpbeyJUcmFuc2NyaXB0Ijp7IlBhcnRpY2lwYW50SWQiOiJBR0VOVCIsIlBhcnRpY2lwYW50Um9sZSI6IkFHRU5UIiwiQ29udGVudCI6IndpbmRvdyBpcyBub3QuIiwiQmVnaW5PZmZzZXRNaWxsaXMiOjQ3MDcsIkVuZE9mZnNldE1pbGxpcyI6NTgxNywiSWQiOiJhMGQzZDk3YS1iMmFhLTQzNjQtOTg5OC1lYzVmNDJiYjRlMTAiLCJJc3N1ZXNEZXRlY3RlZCI6W10sIlRpbWUiOnsiQWJzb2x1dGVUaW1lIjoiMjAyNi0wMy0wNVQwMzozNDo1MC4yOTlaIn0sIlNlbnRpbWVudCI6Ik5FR0FUSVZFIn19XX0=",
                "approximateArrivalTimestamp": 1772681692.228
            },
            "eventSource": "aws:kinesis",
            "eventVersion": "1.0",
            "eventID": "shardId-000000000000:49672325321884874900553012042075994768357877832912732162",
            "eventName": "aws:kinesis:record",
            "invokeIdentityArn": "arn:aws:iam::891831325105:role/service-role/v2-connect-lambda-role",
            "awsRegion": "us-east-1",
            "eventSourceARN": "arn:aws:kinesis:us-east-1:891831325105:stream/connect-contact-lens-realtime"
        },
        {
            "kinesis": {
                "kinesisSchemaVersion": "1.0",
                "partitionKey": "ed821202-8807-4c3c-b19f-c8fc17d0c6bd",
                "sequenceNumber": "49672325321884874900553012042103800062209014235211497474",
                "data": "eyJWZXJzaW9uIjoiMS4wLjAiLCJDaGFubmVsIjoiVk9JQ0UiLCJBY2NvdW50SWQiOiI4OTE4MzEzMjUxMDUiLCJJbnN0YW5jZUlkIjoiZThiYmExMDgtYjYwMy00MzE3LWI5YmYtOTNiZjk1ZjA5NjM4IiwiQ29udGFjdElkIjoiZWQ4MjEyMDItODgwNy00YzNjLWIxOWYtYzhmYzE3ZDBjNmJkIiwiTGFuZ3VhZ2VDb2RlIjoiZW4tVVMiLCJFdmVudFR5cGUiOiJTRUdNRU5UUyIsIlNlZ21lbnRzIjpbeyJVdHRlcmFuY2UiOnsiUGFydGljaXBhbnRJZCI6IkNVU1RPTUVSIiwiUGFydGljaXBhbnRSb2xlIjoiQ1VTVE9NRVIiLCJCZWdpbk9mZnNldE1pbGxpcyI6MjYxNywiRW5kT2Zmc2V0TWlsbGlzIjo2ODU3LCJJZCI6ImZiMDRmYzdiLWRjMmQtNDAwZS1iM2E1LWUyN2JjOGQ5MGU5MCIsIlRyYW5zY3JpcHRJZCI6ImEyZjdjMWUyLTEwYTMtNDMwOS05YmFlLWVkNzM5Y2I5OWMwYSIsIlBhcnRpYWxDb250ZW50IjoiVGhpcyBpcyB0aGUgdGVzdGVyLiBNeSB3aW5kb3cgaXMgbm90IHdvcmsuIiwiVGltZSI6eyJBYnNvbHV0ZVRpbWUiOiIyMDI2LTAzLTA1VDAzOjM0OjUxLjM2MFoifX19XX0=",
                "approximateArrivalTimestamp": 1772681692.29
            },
            "eventSource": "aws:kinesis",
            "eventVersion": "1.0",
            "eventID": "shardId-000000000000:49672325321884874900553012042103800062209014235211497474",
            "eventName": "aws:kinesis:record",
            "invokeIdentityArn": "arn:aws:iam::891831325105:role/service-role/v2-connect-lambda-role",
            "awsRegion": "us-east-1",
            "eventSourceARN": "arn:aws:kinesis:us-east-1:891831325105:stream/connect-contact-lens-realtime"
        },
        {
            "kinesis": {
                "kinesisSchemaVersion": "1.0",
                "partitionKey": "ed821202-8807-4c3c-b19f-c8fc17d0c6bd",
                "sequenceNumber": "49672325321884874900553012042248871160562769804895715330",
                "data": "eyJWZXJzaW9uIjoiMS4wLjAiLCJDaGFubmVsIjoiVk9JQ0UiLCJBY2NvdW50SWQiOiI4OTE4MzEzMjUxMDUiLCJJbnN0YW5jZUlkIjoiZThiYmExMDgtYjYwMy00MzE3LWI5YmYtOTNiZjk1ZjA5NjM4IiwiQ29udGFjdElkIjoiZWQ4MjEyMDItODgwNy00YzNjLWIxOWYtYzhmYzE3ZDBjNmJkIiwiTGFuZ3VhZ2VDb2RlIjoiZW4tVVMiLCJFdmVudFR5cGUiOiJTRUdNRU5UUyIsIlNlZ21lbnRzIjpbeyJUcmFuc2NyaXB0Ijp7IlBhcnRpY2lwYW50SWQiOiJDVVNUT01FUiIsIlBhcnRpY2lwYW50Um9sZSI6IkNVU1RPTUVSIiwiQ29udGVudCI6IlRoaXMgaXMgdGhlIHRlc3Rlci4gTXkgd2luZG93IGlzIG5vdCB3b3JrLiIsIkJlZ2luT2Zmc2V0TWlsbGlzIjoyNjE3LCJFbmRPZmZzZXRNaWxsaXMiOjY4NTcsIklkIjoiYTJmN2MxZTItMTBhMy00MzA5LTliYWUtZWQ3MzljYjk5YzBhIiwiSXNzdWVzRGV0ZWN0ZWQiOlt7IkNoYXJhY3Rlck9mZnNldHMiOnsiQmVnaW5PZmZzZXRDaGFyIjoyMCwiRW5kT2Zmc2V0Q2hhciI6NDF9fV0sIlRpbWUiOnsiQWJzb2x1dGVUaW1lIjoiMjAyNi0wMy0wNVQwMzozNDo1MS4zNjBaIn0sIlNlbnRpbWVudCI6Ik5FR0FUSVZFIn19XX0=",
                "approximateArrivalTimestamp": 1772681692.584
            },
            "eventSource": "aws:kinesis",
            "eventVersion": "1.0",
            "eventID": "shardId-000000000000:49672325321884874900553012042248871160562769804895715330",
            "eventName": "aws:kinesis:record",
            "invokeIdentityArn": "arn:aws:iam::891831325105:role/service-role/v2-connect-lambda-role",
            "awsRegion": "us-east-1",
            "eventSourceARN": "arn:aws:kinesis:us-east-1:891831325105:stream/connect-contact-lens-realtime"
        }
    ]
}
```


# SSE server
Statud: Pending, Use python implement

/transcript-stream # for client
/push              # for lambda


```js
import express from 'express';
const app = express();
const PORT = 3000;

let clients = [];

app.get('/transcript-stream', (req, res) => {
  res.set({
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive'
  });
  res.flushHeaders();

  // 保存客户端
  clients.push(res);

  req.on('close', () => {
    clients = clients.filter(c => c !== res);
  });
});

// Lambda 调用这个函数推送数据
export function pushToClients(data) {
  const payload = `data: ${JSON.stringify(data)}\n\n`;
  clients.forEach(client => client.write(payload));
}

app.listen(PORT, () => console.log(`SSE server running on ${PORT}`));
```

# SSE client
Status: Pending
- 1. simple page to show real-time transcrit
- 2. add feature for `Live Caption` for customer


# Features

